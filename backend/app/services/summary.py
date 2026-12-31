"""Works out the sales summary for one day or a range of days."""

from datetime import date, datetime, time, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Order, OrderItem, Store, utc_now
from app.schemas import SummaryOut, TopItemOut

# South Africa is always two hours ahead of UTC. It has no daylight saving.
SOUTH_AFRICA = timezone(timedelta(hours=2))
TOP_ITEM_COUNT = 5


def today_in_south_africa() -> date:
    return utc_now().astimezone(SOUTH_AFRICA).date()


def get_sales_summary(
    db: Session, store: Store, from_date: date, to_date: date
) -> SummaryOut:
    """Summarise the orders placed at this store between two South African days.

    Both days are included, so the same date twice means that one day.

    Only collected orders count as sales. Customers pay at the counter, so an
    order that was never collected has probably not been paid for.
    """
    start = datetime.combine(from_date, time.min, tzinfo=SOUTH_AFRICA)
    end = datetime.combine(to_date, time.min, tzinfo=SOUTH_AFRICA) + timedelta(days=1)
    placed_in_range = (
        Order.store_id == store.id,
        Order.created_at >= start,
        Order.created_at < end,
    )

    collected_count = collected_cents = 0
    open_count = open_cents = 0
    rows = db.execute(
        select(Order.status, func.count(), func.sum(Order.total_cents))
        .where(
            *placed_in_range,
            Order.cancelled_at.is_(None),
            Order.not_collected_at.is_(None),
        )
        .group_by(Order.status)
    )
    for status, count, cents in rows:
        if status == "collected":
            collected_count += count
            collected_cents += cents
        else:
            open_count += count
            open_cents += cents

    not_collected_count, not_collected_cents = db.execute(
        select(func.count(), func.coalesce(func.sum(Order.total_cents), 0)).where(
            *placed_in_range, Order.not_collected_at.is_not(None)
        )
    ).one()
    cancelled_count = db.scalar(
        select(func.count()).where(*placed_in_range, Order.cancelled_at.is_not(None))
    )

    quantity = func.sum(OrderItem.quantity)
    top_items = db.execute(
        select(OrderItem.item_name, quantity)
        .join(Order, Order.id == OrderItem.order_id)
        .where(*placed_in_range, Order.status == "collected")
        .group_by(OrderItem.item_name)
        .order_by(quantity.desc(), OrderItem.item_name)
        .limit(TOP_ITEM_COUNT)
    )

    return SummaryOut(
        from_date=from_date,
        to_date=to_date,
        sales_cents=collected_cents,
        collected_count=collected_count,
        open_count=open_count,
        open_cents=open_cents,
        not_collected_count=not_collected_count,
        not_collected_cents=not_collected_cents,
        cancelled_count=cancelled_count,
        top_items=[
            TopItemOut(item_name=name, quantity=sold) for name, sold in top_items
        ],
    )
