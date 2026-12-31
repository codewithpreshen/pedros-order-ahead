"""The rules for placing an order."""

import secrets
from datetime import timedelta

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.models import (
    MenuItem,
    Order,
    OrderItem,
    OrderItemOptions,
    SoldOutItem,
    Store,
    utc_now,
)
from app.schemas import OrderIn
from app.services.menu import get_piece_choice_ids, needs_flavour

# One mobile number can place this many orders at a store in this much time.
MOST_RECENT_ORDERS = 3
SPAM_WINDOW = timedelta(hours=1)


class OrderRefused(Exception):
    """The order can't be placed. The message is safe to show the customer."""


class TooManyOrders(Exception):
    """This mobile number has placed too many orders."""


class AlreadyStarted(Exception):
    """It is too late to cancel this order."""


def place_order(db: Session, store: Store, data: OrderIn) -> tuple[Order, bool]:
    """Place an order. Returns the order, and whether it is a new one.

    Everything here is one transaction. If the order is refused, nothing is
    saved and the order number is not used up.
    """
    # Taking a number locks this store's row until we commit or roll back, so
    # two orders at the same store go one after the other. The second tap of a
    # double tap waits here, and then finds the first tap's order below.
    next_number = db.scalar(
        update(Store)
        .where(Store.id == store.id)
        .values(next_order_number=Store.next_order_number + 1)
        .returning(Store.next_order_number)
    )

    # This comes before the other checks. A retry must return the first order
    # even if an item has sold out since.
    key = str(data.idempotency_key)
    existing = db.scalar(
        select(Order).where(Order.store_id == store.id, Order.idempotency_key == key)
    )
    if existing is not None:
        db.rollback()  # Gives back the order number.
        return existing, False

    check_not_spam(db, store, data.mobile)
    menu_items = load_available_items(db, store, data)
    check_options(db, menu_items, data)

    # The prices come from the database, never from the browser.
    total_cents = sum(
        menu_items[line.menu_item_id].price_cents * line.quantity
        for line in data.items
    )
    if total_cents != data.expected_total_cents:
        raise OrderRefused("Prices have changed. Please check your new total.")

    order = Order(
        store_id=store.id,
        order_number=next_number - 1,
        public_token=secrets.token_urlsafe(16),
        idempotency_key=key,
        customer_name=data.customer_name,
        mobile=data.mobile,
        total_cents=total_cents,
        items=[
            OrderItem(
                menu_item_id=line.menu_item_id,
                item_name=menu_items[line.menu_item_id].name,
                unit_price_cents=menu_items[line.menu_item_id].price_cents,
                quantity=line.quantity,
                options=(
                    OrderItemOptions(**line.options.model_dump())
                    if line.options
                    else None
                ),
            )
            for line in data.items
        ],
    )
    db.add(order)
    db.commit()
    return order, True


def check_not_spam(db: Session, store: Store, mobile: str) -> None:
    """Stop one mobile number from filling up the kitchen's screen.

    Collected orders don't count, because someone really came for them.
    Cancelled ones do, or ordering and cancelling could go on forever.

    The store's row is already locked, so orders sent at the same moment are
    counted one after the other and can't slip past together.
    """
    recent_orders = db.scalar(
        select(func.count()).where(
            Order.store_id == store.id,
            Order.mobile == mobile,
            Order.status != "collected",
            Order.created_at > utc_now() - SPAM_WINDOW,
        )
    )
    if recent_orders >= MOST_RECENT_ORDERS:
        raise TooManyOrders


def load_available_items(
    db: Session, store: Store, data: OrderIn
) -> dict[int, MenuItem]:
    """Find the ordered items, or refuse if any can't be bought right now."""
    wanted_ids = {line.menu_item_id for line in data.items}
    menu_items = {
        item.id: item
        for item in db.scalars(
            select(MenuItem).where(MenuItem.id.in_(wanted_ids), MenuItem.is_active)
        )
    }
    if len(menu_items) != len(wanted_ids):
        raise OrderRefused("An item in your cart is no longer on the menu.")

    sold_out_ids = db.scalars(
        select(SoldOutItem.menu_item_id)
        .where(
            SoldOutItem.store_id == store.id,
            SoldOutItem.menu_item_id.in_(wanted_ids),
        )
        .order_by(SoldOutItem.menu_item_id)
    ).all()
    if sold_out_ids:
        names = ", ".join(menu_items[item_id].name for item_id in sold_out_ids)
        raise OrderRefused(f"Sold out at {store.name}: {names}.")

    return menu_items


def check_options(db: Session, menu_items: dict[int, MenuItem], data: OrderIn) -> None:
    """Refuse the order if the kitchen wouldn't know how to make an item."""
    piece_choice_ids = get_piece_choice_ids(db)
    for line in data.items:
        item = menu_items[line.menu_item_id]
        if not needs_flavour(item):
            if line.options:
                raise OrderRefused(f"{item.name} doesn't come with choices.")
            continue

        if line.options is None:
            raise OrderRefused(f"Please choose a flavour for {item.name}.")
        needs_piece = item.id in piece_choice_ids
        if needs_piece and line.options.piece is None:
            raise OrderRefused(f"Please choose leg or breast for {item.name}.")
        if line.options.piece and not needs_piece:
            raise OrderRefused(f"{item.name} doesn't come as a leg or breast.")


def cancel_order(db: Session, token: str) -> Order | None:
    """Cancel an order the kitchen hasn't started. Returns None if unknown.

    The check and the change are one statement, just like in advance_order. If
    Thandi cancels at the same moment that Sipho taps "Start cooking", the
    database lets one of them go first, and the other then changes nothing.
    """
    db.execute(
        update(Order)
        .where(
            Order.public_token == token,
            Order.status == "received",
            Order.cancelled_at.is_(None),
        )
        .values(cancelled_at=utc_now())
    )
    db.commit()

    order = db.scalar(select(Order).where(Order.public_token == token))
    # Cancelling twice is fine. The second time just returns the order.
    if order is not None and order.cancelled_at is None:
        raise AlreadyStarted
    return order
