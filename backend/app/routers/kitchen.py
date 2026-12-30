"""Routes for the kitchen screen."""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Path

from app.dependencies import CurrentStore, Db
from app.models import Order, utc_now
from app.schemas import (
    LARGEST_ID,
    AdvanceIn,
    KitchenItemOut,
    KitchenOrderOut,
    KitchenOut,
    StoreOut,
)
from app.services.kitchen import advance_order, get_open_orders

router = APIRouter(prefix="/api/stores/{slug}/kitchen", tags=["kitchen"])


@router.get("/orders", response_model=KitchenOut)
def list_open_orders(store: CurrentStore, db: Db):
    return KitchenOut(
        store=StoreOut.model_validate(store),
        orders=[to_kitchen_order(order) for order in get_open_orders(db, store)],
    )


@router.post("/orders/{order_id}/advance", response_model=KitchenOrderOut)
def advance(
    store: CurrentStore,
    order_id: Annotated[int, Path(ge=1, le=LARGEST_ID)],
    data: AdvanceIn,
    db: Db,
):
    order = advance_order(db, store, order_id, data.from_status)
    if order is None:
        raise HTTPException(status_code=404, detail="Order not found.")
    return to_kitchen_order(order)


def to_kitchen_order(order: Order) -> KitchenOrderOut:
    # Worked out here because the tablet's clock could be wrong.
    waiting = utc_now() - order.created_at
    return KitchenOrderOut(
        id=order.id,
        order_number=order.order_number,
        customer_name=order.customer_name,
        status=order.status,
        waiting_minutes=max(0, int(waiting.total_seconds() // 60)),
        items=[KitchenItemOut.model_validate(item) for item in order.items],
    )
