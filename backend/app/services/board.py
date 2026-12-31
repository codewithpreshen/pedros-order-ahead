"""Chooses which orders the TV at the counter shows."""

from datetime import timedelta

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models import Order, Store, utc_now

# If nobody collects an order, it leaves the TV after this long. The kitchen
# still sees it. Otherwise no-shows would slowly fill up the board.
SHOW_READY_FOR = timedelta(hours=1)


def get_board(db: Session, store: Store) -> tuple[list[str], list[str]]:
    """The order numbers being made, and the ones ready to collect."""
    orders = list(
        db.scalars(
            select(Order).where(
                Order.store_id == store.id,
                Order.not_collected_at.is_(None),
                or_(
                    Order.status == "preparing",
                    (Order.status == "ready")
                    & (Order.ready_at > utc_now() - SHOW_READY_FOR),
                ),
            )
        )
    )
    preparing = [order for order in orders if order.status == "preparing"]
    ready = [order for order in orders if order.status == "ready"]

    # The next one to be ready comes first. The newest ready one comes first
    # too, because that customer hasn't seen it yet.
    preparing.sort(key=lambda order: order.created_at)
    ready.sort(key=lambda order: order.ready_at, reverse=True)
    return (
        [order.order_code for order in preparing],
        [order.order_code for order in ready],
    )
