"""The rules for placing an order."""

import secrets

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models import MenuItem, Order, OrderItem, SoldOutItem, Store
from app.schemas import OrderIn


class OrderRefused(Exception):
    """The order can't be placed. The message is safe to show the customer."""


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

    menu_items = load_available_items(db, store, data)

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
            )
            for line in data.items
        ],
    )
    db.add(order)
    db.commit()
    return order, True


def load_available_items(
    db: Session, store: Store, data: OrderIn
) -> dict[int, MenuItem]:
    """Find the ordered items, or refuse if any can't be bought right now."""
    wanted_ids = [line.menu_item_id for line in data.items]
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
