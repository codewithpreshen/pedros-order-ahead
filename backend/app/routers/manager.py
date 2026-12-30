"""Routes for the manager screen."""

from datetime import date
from typing import Annotated, get_args

from fastapi import APIRouter, Depends, HTTPException, Path, Query
from sqlalchemy import select

from app.dependencies import CurrentStore, Db
from app.models import MenuItem
from app.schemas import (
    LARGEST_ID,
    Category,
    ManagerItemOut,
    ManagerMenuOut,
    MenuItemIn,
    SoldOutIn,
    StoreOut,
    SummaryOut,
)
from app.services.menu import (
    NameTaken,
    get_image_urls,
    get_piece_choice_ids,
    get_sold_out_ids,
    needs_flavour,
    save_menu_item,
    set_sold_out,
)
from app.services.summary import get_sales_summary, today_in_south_africa

router = APIRouter(prefix="/api/stores/{slug}/manager", tags=["manager"])


def get_menu_item(item_id: Annotated[int, Path(ge=1, le=LARGEST_ID)], db: Db):
    """Find the item named in the URL, or answer 404."""
    item = db.get(MenuItem, item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Menu item not found.")
    return item


CurrentItem = Annotated[MenuItem, Depends(get_menu_item)]
SummaryDate = Annotated[date, Query(ge=date(2020, 1, 1), le=date(2100, 1, 1))]


@router.get("/menu", response_model=ManagerMenuOut)
def get_manager_menu(store: CurrentStore, db: Db):
    """The whole menu, including hidden items."""
    sold_out_ids = get_sold_out_ids(db, store)
    image_urls = get_image_urls(db)
    piece_choice_ids = get_piece_choice_ids(db)
    items = db.scalars(select(MenuItem).order_by(MenuItem.id))
    return ManagerMenuOut(
        store=StoreOut.model_validate(store),
        categories=list(get_args(Category)),
        items=[
            ManagerItemOut(
                id=item.id,
                name=item.name,
                description=item.description,
                category=item.category,
                price_cents=item.price_cents,
                image_url=image_urls.get(item.id),
                is_active=item.is_active,
                sold_out=item.id in sold_out_ids,
                needs_flavour=needs_flavour(item),
                needs_piece=item.id in piece_choice_ids,
            )
            for item in items
        ],
    )


# 204 means "done, nothing to send back". The screen loads the menu again.
@router.post("/menu", status_code=204)
def add_menu_item(_store: CurrentStore, data: MenuItemIn, db: Db):
    save_or_refuse(db, MenuItem(), data)


@router.put("/menu/{item_id}", status_code=204)
def change_menu_item(
    _store: CurrentStore, item: CurrentItem, data: MenuItemIn, db: Db
):
    save_or_refuse(db, item, data)


@router.put("/menu/{item_id}/sold-out", status_code=204)
def change_sold_out(store: CurrentStore, item: CurrentItem, data: SoldOutIn, db: Db):
    set_sold_out(db, store, item, data.sold_out)


@router.get("/summary", response_model=SummaryOut)
def sales_summary(
    store: CurrentStore,
    db: Db,
    from_date: SummaryDate | None = None,
    to_date: SummaryDate | None = None,
):
    """Sales from one day to another. Without dates, this is today."""
    to_date = to_date or today_in_south_africa()
    from_date = from_date or to_date
    if from_date > to_date:
        raise HTTPException(
            status_code=422, detail="The from date must not be after the to date."
        )
    return get_sales_summary(db, store, from_date, to_date)


def save_or_refuse(db: Db, item: MenuItem, data: MenuItemIn) -> None:
    try:
        save_menu_item(db, item, data)
    except NameTaken as error:
        raise HTTPException(
            status_code=409, detail=f"There is already an item called {data.name}."
        ) from error
