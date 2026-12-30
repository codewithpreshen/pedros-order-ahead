"""Routes for the customer screens, like a CustomerController."""

from fastapi import APIRouter
from sqlalchemy import select

from app.dependencies import CurrentStore, Db
from app.models import MenuItem, SoldOutItem, Store
from app.schemas import MenuItemOut, MenuOut, StoreOut

router = APIRouter(prefix="/api/stores", tags=["customer"])


@router.get("", response_model=list[StoreOut])
def list_stores(db: Db):
    return db.scalars(select(Store).order_by(Store.name)).all()


@router.get("/{slug}/menu", response_model=MenuOut)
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
