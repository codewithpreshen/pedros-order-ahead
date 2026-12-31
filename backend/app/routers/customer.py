"""Routes for the customer screens, like a CustomerController."""

from typing import Annotated, get_args

from fastapi import APIRouter, HTTPException, Path, Response
from sqlalchemy import select

from app.dependencies import CurrentStore, Db
from app.models import MenuImage, MenuItem, Order, Store
from app.schemas import (
    Flavour,
    MenuItemOut,
    MenuOut,
    OrderIn,
    OrderOut,
    Piece,
    StoreOut,
)
from app.services.menu import (
    get_image_urls,
    get_piece_choice_ids,
    get_sold_out_ids,
    needs_flavour,
)
from app.services.orders import (
    MOST_RECENT_ORDERS,
    AlreadyStarted,
    OrderRefused,
    TooManyOrders,
    cancel_order,
    place_order,
)

# A random token in the URL, made by secrets.token_urlsafe.
UrlToken = Annotated[str, Path(pattern="^[A-Za-z0-9_-]+$", max_length=64)]

router = APIRouter(prefix="/api", tags=["customer"])


@router.get("/stores", response_model=list[StoreOut])
def list_stores(db: Db):
    return db.scalars(select(Store).order_by(Store.name)).all()


@router.get("/stores/{slug}/menu", response_model=MenuOut)
def get_menu(store: CurrentStore, db: Db):
    """The shared menu, marked with what is sold out at this store."""
    sold_out_ids = get_sold_out_ids(db, store)
    image_urls = get_image_urls(db)
    piece_choice_ids = get_piece_choice_ids(db)
    menu_items = db.scalars(
        select(MenuItem).where(MenuItem.is_active).order_by(MenuItem.id)
    )

    return MenuOut(
        store=StoreOut.model_validate(store),
        pieces=list(get_args(Piece)),
        flavours=list(get_args(Flavour)),
        items=[
            MenuItemOut(
                id=item.id,
                name=item.name,
                description=item.description,
                category=item.category,
                price_cents=item.price_cents,
                image_url=image_urls.get(item.id),
                sold_out=item.id in sold_out_ids,
                needs_flavour=needs_flavour(item),
                needs_piece=item.id in piece_choice_ids,
            )
            for item in menu_items
        ],
    )


@router.get("/menu-images/{token}")
def get_menu_image(token: UrlToken, db: Db):
    jpeg = db.scalar(select(MenuImage.jpeg).where(MenuImage.token == token))
    if jpeg is None:
        raise HTTPException(status_code=404, detail="Picture not found.")
    return Response(
        jpeg,
        media_type="image/jpeg",
        headers={
            # Phones download each picture once. A changed one has a new address.
            "Cache-Control": "public, max-age=31536000, immutable",
        },
    )


@router.post("/stores/{slug}/orders", response_model=OrderOut, status_code=201)
def create_order(store: CurrentStore, data: OrderIn, db: Db, response: Response):
    try:
        order, is_new = place_order(db, store, data)
    except OrderRefused as refused:
        # 409 means the request was valid but clashes with the current menu.
        raise HTTPException(status_code=409, detail=str(refused)) from refused
    except TooManyOrders as too_many:
        raise HTTPException(
            status_code=429,
            detail=f"This number already has {MOST_RECENT_ORDERS} orders from the "
            "last hour. Please collect those first, or order at the counter.",
        ) from too_many

    if not is_new:
        response.status_code = 200  # A repeat: nothing new was created.
    return order


@router.get("/orders/{token}", response_model=OrderOut)
def track_order(token: UrlToken, db: Db):
    """Find an order by its secret token. Order numbers are easy to guess, so
    they can't be used to look up someone else's order."""
    order = db.scalar(select(Order).where(Order.public_token == token))
    if order is None:
        raise HTTPException(status_code=404, detail="Order not found.")
    return order


@router.post("/orders/{token}/cancel", response_model=OrderOut)
def cancel(token: UrlToken, db: Db):
    try:
        order = cancel_order(db, token)
    except AlreadyStarted as too_late:
        raise HTTPException(
            status_code=409,
            detail="The kitchen has already started your order, "
            "so it can't be cancelled.",
        ) from too_late
    if order is None:
        raise HTTPException(status_code=404, detail="Order not found.")
    return order
