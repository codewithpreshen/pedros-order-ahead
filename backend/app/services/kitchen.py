"""The rules for the kitchen screen."""

from sqlalchemy import select, update
from sqlalchemy.orm import Session, selectinload

from app.models import Order, OrderItem, Store, utc_now
from app.services.sms import send_ready_sms

# Each status, and the one that comes after it.
NEXT_STATUS = {"received": "preparing", "preparing": "ready", "ready": "collected"}


def get_open_orders(db: Session, store: Store) -> list[Order]:
    """This store's orders that aren't finished yet, longest waiting first."""
    return list(
        db.scalars(
            select(Order)
            .where(
                Order.store_id == store.id,
                Order.status != "collected",
                Order.cancelled_at.is_(None),
                Order.not_collected_at.is_(None),
            )
            .order_by(Order.created_at, Order.id)
            # Load all the lines in one query and all their options in another,
            # not one query per order.
            .options(selectinload(Order.items).selectinload(OrderItem.options))
        )
    )


def advance_order(
    db: Session, store: Store, order_id: int, from_status: str
) -> Order | None:
    """Move an order one step along. Returns None if this store has no such order.

    from_status is what the screen showed when the button was tapped. If the
    order has already moved on, nothing changes, so a double tap or two tablets
    can't skip a step.
    """
    new_status = NEXT_STATUS[from_status]
    # The check and the change are one statement, so nothing can happen between
    # them. For example, moving to "ready" also fills in ready_at.
    result = db.execute(
        update(Order)
        .where(
            Order.id == order_id,
            Order.store_id == store.id,
            Order.status == from_status,
            Order.cancelled_at.is_(None),
            Order.not_collected_at.is_(None),
        )
        .values({"status": new_status, f"{new_status}_at": utc_now()})
    )
    db.commit()
    order = db.scalar(
        select(Order).where(Order.id == order_id, Order.store_id == store.id)
    )

    # After the commit, so we never announce a change that wasn't saved. Of two
    # taps, only one changes the row, so the customer gets only one SMS.
    was_moved = result.rowcount == 1
    if was_moved and new_status == "ready":
        send_ready_sms(order)
    return order


def mark_not_collected(db: Session, store: Store, order_id: int) -> Order | None:
    """Close a ready order that nobody came for, so it never counts as a sale.

    Returns None if this store has no such order. One statement checks and
    changes, just like in advance_order. If one tablet taps "Mark as collected"
    and another "Not collected", only the first one changes anything.
    """
    db.execute(
        update(Order)
        .where(
            Order.id == order_id,
            Order.store_id == store.id,
            Order.status == "ready",
            Order.not_collected_at.is_(None),
        )
        .values(not_collected_at=utc_now())
    )
    db.commit()
    return db.scalar(
        select(Order).where(Order.id == order_id, Order.store_id == store.id)
    )
