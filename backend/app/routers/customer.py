"""Routes for the customer screens, like a CustomerController."""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Response
from sqlalchemy import select

from app.dependencies import CurrentStore, Db
from app.models import MenuItem, Order, SoldOutItem, Store
from app.schemas import MenuItemOut, MenuOut, OrderIn, OrderOut, StoreOut
from app.services.orders import OrderRefused, place_order

router = APIRouter(prefix="/api", tags=["customer"])


@router.get("/stores", response_model=list[StoreOut])
def list_stores(db: Db):
    return db.scalars(select(Store).order_by(Store.name)).all()


@router.get("/stores/{slug}/menu", response_model=MenuOut)
def get_menu(store: CurrentStore, db: Db):
    """The shared menu, marked with what is sold out at this store."""
    sold_out_ids = set(
        db.scalars(
            select(SoldOutItem.menu_item_id).where(SoldOutItem.store_id == store.id)
        )
    )
    menu_items = db.scalars(
        select(MenuItem).where(MenuItem.is_active).order_by(MenuItem.id)
    )

    return MenuOut(
        store=StoreOut.model_validate(store),
        items=[
            MenuItemOut(
                id=item.id,
                name=item.name,
                description=item.description,
                category=item.category,
                price_cents=item.price_cents,
                sold_out=item.id in sold_out_ids,
            )
            for item in menu_items
        ],
    )


@router.post("/stores/{slug}/orders", response_model=OrderOut, status_code=201)
def create_order(store: CurrentStore, data: OrderIn, db: Db, response: Response):
    try:
        order, is_new = place_order(db, store, data)
    except OrderRefused as refused:
        # 409 means the request was valid but clashes with the current menu.
        raise HTTPException(status_code=409, detail=str(refused)) from refused

    if not is_new:
        response.status_code = 200  # A repeat: nothing new was created.
    return order


@router.get("/orders/{token}", response_model=OrderOut)
def track_order(
    token: Annotated[str, Path(pattern="^[A-Za-z0-9_-]+$", max_length=64)], db: Db
):
    """Find an order by its secret token. Order numbers are easy to guess, so
    they can't be used to look up someone else's order."""
    order = db.scalar(select(Order).where(Order.public_token == token))
    if order is None:
        raise HTTPException(status_code=404, detail="Order not found.")
    return order
