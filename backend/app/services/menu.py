"""The rules for changing the menu and marking items sold out."""

import secrets

from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import MenuImage, MenuItem, PieceChoiceItem, SoldOutItem, Store
from app.schemas import MenuItemIn


# Everything we sell in these categories has chicken in it.
FLAVOURED_CATEGORIES = {"Chicken", "Burgers"}


class NameTaken(Exception):
    """Another item already has this name."""


def get_sold_out_ids(db: Session, store: Store) -> set[int]:
    """The ids of the items that are sold out at this store only."""
    return set(
        db.scalars(
            select(SoldOutItem.menu_item_id).where(SoldOutItem.store_id == store.id)
        )
    )


def needs_flavour(item: MenuItem) -> bool:
    return item.category in FLAVOURED_CATEGORIES


def get_piece_choice_ids(db: Session) -> set[int]:
    """The ids of the items where the customer must choose leg or breast."""
    return set(db.scalars(select(PieceChoiceItem.menu_item_id)))


def get_image_urls(db: Session) -> dict[int, str]:
    """The address of each item's picture. Items without one are left out."""
    rows = db.execute(select(MenuImage.menu_item_id, MenuImage.token))
    return {item_id: f"/api/menu-images/{token}" for item_id, token in rows}


def save_menu_item(db: Session, item: MenuItem, data: MenuItemIn) -> None:
    """Save a new or changed item. The menu is shared, so both stores see it."""
    if item.id is not None:
        # Lock the item, so two saves at once can't both add a picture.
        db.refresh(item, with_for_update=True)

    # Hidden items count too. Priya should show the old one again instead.
    same_name = select(MenuItem.id).where(func.lower(MenuItem.name) == data.name.lower())
    if item.id is not None:  # Changing an item: don't compare it with itself.
        same_name = same_name.where(MenuItem.id != item.id)
    if db.scalar(same_name.limit(1)) is not None:
        raise NameTaken

    item.name = data.name
    item.description = data.description
    item.category = data.category
    item.price_cents = data.price_cents
    item.is_active = data.is_active
    db.add(item)
    db.flush()  # Gives a new item its id, which the rows below need.

    db.execute(delete(PieceChoiceItem).where(PieceChoiceItem.menu_item_id == item.id))
    if data.needs_piece:
        db.add(PieceChoiceItem(menu_item_id=item.id))

    if data.new_image or data.remove_image:
        db.execute(delete(MenuImage).where(MenuImage.menu_item_id == item.id))
    if data.new_image:
        db.add(
            MenuImage(
                menu_item_id=item.id,
                token=secrets.token_urlsafe(16),
                jpeg=data.new_image,
            )
        )
    db.commit()  # Everything is saved together or not at all.


def set_sold_out(db: Session, store: Store, item: MenuItem, sold_out: bool) -> None:
    """Mark an item sold out, or back on sale, at this store only."""
    if not sold_out:
        db.execute(
            delete(SoldOutItem).where(
                SoldOutItem.store_id == store.id,
                SoldOutItem.menu_item_id == item.id,
            )
        )
        db.commit()
        return

    db.add(SoldOutItem(store_id=store.id, menu_item_id=item.id))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()  # It was already sold out, which is what we want.
