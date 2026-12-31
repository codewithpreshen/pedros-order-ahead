"""Stores and a made-up sample menu, added when the database is empty."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import MenuItem, PieceChoiceItem, SoldOutItem, Store

# From the store finder on pedroschicken.co.za.
STORE_ADDRESSES = {
    "umhlanga": "Shop 142, 6 Aurora Drive, Umhlanga, 4319",
    "pinetown": "MC Centre, 36 Josiah Gumede Road, Pinetown, 3610",
}

# Name, description, category, price in cents.
SAMPLE_MENU = [
    ("Quarter Chicken", "Flame-grilled, leg or breast", "Chicken", 4490),
    ("Half Chicken", "Flame-grilled, serves one hungry person", "Chicken", 7990),
    ("Full Chicken", "Flame-grilled, serves three to four", "Chicken", 14990),
    ("6 Wings", "Flame-grilled wings", "Chicken", 5990),
    ("Chicken Burger", "Grilled fillet, lettuce and mayo", "Burgers", 5490),
    ("Double Chicken Burger", "Two grilled fillets and cheese", "Burgers", 7990),
    ("Chicken Wrap", "Grilled strips, lettuce and tomato", "Burgers", 5990),
    ("Regular Chips", "", "Sides", 2490),
    ("Large Chips", "", "Sides", 3490),
    ("Coleslaw", "", "Sides", 1990),
    ("Garlic Roll", "", "Sides", 1490),
    ("Portuguese Roll", "", "Sides", 599),
    ("Regular Rice", "", "Sides", 1799),
    ("Large Rice", "", "Sides", 2799),
    ("Coke 440ml", "", "Drinks", 1799),
    ("Coke Lite 440ml", "", "Drinks", 1799),
    ("Fanta 440ml", "", "Drinks", 1799),
    ("Stoney 440ml", "", "Drinks", 1799),
    ("Sparberry 440ml", "", "Drinks", 1799),
    ("Twist 440ml", "", "Drinks", 1799),
    ("Still Water 500ml", "", "Drinks", 1490),
]


def seed_if_empty(db: Session) -> None:
    """Add the sample data once. Never touch a database already in use."""
    if db.scalar(select(Store).limit(1)) is not None:
        return

    umhlanga = Store(
        slug="umhlanga", name="Umhlanga", address=STORE_ADDRESSES["umhlanga"]
    )
    pinetown = Store(
        slug="pinetown", name="Pinetown", address=STORE_ADDRESSES["pinetown"]
    )
    menu = [
        MenuItem(name=name, description=description, category=category, price_cents=price)
        for name, description, category, price in SAMPLE_MENU
    ]
    db.add_all([umhlanga, pinetown, *menu])
    db.flush()  # Sends the inserts so the new rows get their ids.

    # One sold-out item at one store, to show that the lists are separate.
    wings = next(item for item in menu if item.name == "6 Wings")
    db.add(SoldOutItem(store_id=pinetown.id, menu_item_id=wings.id))

    quarter = next(item for item in menu if item.name == "Quarter Chicken")
    db.add(PieceChoiceItem(menu_item_id=quarter.id))
    db.commit()


def add_store_addresses(db: Session) -> None:
    """Fill in addresses for stores that were saved before we had them."""
    for store in db.scalars(select(Store).where(Store.address.is_(None))):
        store.address = STORE_ADDRESSES.get(store.slug)
    db.commit()
