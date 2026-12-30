"""Works out the end-of-day summary."""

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


def get_day_summary(db: Session, store: Store, day: date) -> SummaryOut:
    """Summarise the orders placed at this store on one South African day.

    Only collected orders count as sales. Customers pay at the counter, so an
    order that was never collected has probably not been paid for.
    """
    start = datetime.combine(day, time.min, tzinfo=SOUTH_AFRICA)
    placed_today = (
        Order.store_id == store.id,
        Order.created_at >= start,
        Order.created_at < start + timedelta(days=1),
    )

    collected_count = collected_cents = 0
    uncollected_count = uncollected_cents = 0
    rows = db.execute(
        select(Order.status, func.count(), func.sum(Order.total_cents))
        .where(*placed_today)
        .group_by(Order.status)
    )
    for status, count, cents in rows:
        if status == "collected":
            collected_count += count
            collected_cents += cents
        else:
            uncollected_count += count
            uncollected_cents += cents

    quantity = func.sum(OrderItem.quantity)
    top_items = db.execute(
        select(OrderItem.item_name, quantity)
        .join(Order, Order.id == OrderItem.order_id)
        .where(*placed_today, Order.status == "collected")
        .group_by(OrderItem.item_name)
        .order_by(quantity.desc(), OrderItem.item_name)
        .limit(TOP_ITEM_COUNT)
    )

    return SummaryOut(
        date=day,
        sales_cents=collected_cents,
        collected_count=collected_count,
        uncollected_count=uncollected_count,
        uncollected_cents=uncollected_cents,
        top_items=[
            TopItemOut(item_name=name, quantity=sold) for name, sold in top_items
        ],
    )
