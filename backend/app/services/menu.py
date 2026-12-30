"""The rules for changing the menu and marking items sold out."""

from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import MenuItem, SoldOutItem, Store
from app.schemas import MenuItemIn


class NameTaken(Exception):
    """Another item already has this name."""


def get_sold_out_ids(db: Session, store: Store) -> set[int]:
    """The ids of the items that are sold out at this store only."""
    return set(
        db.scalars(
            select(SoldOutItem.menu_item_id).where(SoldOutItem.store_id == store.id)
        )
    )


def save_menu_item(db: Session, item: MenuItem, data: MenuItemIn) -> None:
    """Save a new or changed item. The menu is shared, so both stores see it."""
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
    db.commit()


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
