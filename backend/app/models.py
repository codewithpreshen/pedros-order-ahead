"""Database tables, like Entity Framework entities."""

from datetime import datetime, timezone

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    LargeBinary,
    String,
    TypeDecorator,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class UtcDateTime(TypeDecorator):
    """Store times in UTC and always read them back marked as UTC.

    Postgres remembers the time zone but SQLite drops it, so without this the
    same code would behave differently on the two databases.
    """

    impl = DateTime(timezone=True)
    cache_ok = True

    def process_bind_param(self, value, dialect):
        return None if value is None else value.astimezone(timezone.utc)

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)


class Store(Base):
    __tablename__ = "stores"

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(40), unique=True)
    name: Mapped[str] = mapped_column(String(80))
    next_order_number: Mapped[int] = mapped_column(default=1)
    # Can be empty because it was added after the first stores were saved.
    address: Mapped[str | None] = mapped_column(String(120))


class MenuItem(Base):
    """One menu and price list, shared by both stores."""

    __tablename__ = "menu_items"
    __table_args__ = (CheckConstraint("price_cents > 0", name="price_above_zero"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80))
    description: Mapped[str] = mapped_column(String(200), default="")
    category: Mapped[str] = mapped_column(String(40))
    price_cents: Mapped[int]
    # Items are hidden, never deleted, because old orders point to them.
    is_active: Mapped[bool] = mapped_column(default=True)


class MenuImage(Base):
    """The picture of a menu item, if it has one.

    It is in the database because the free host wipes its disk on every
    restart. It has its own table so that loading the menu doesn't also load
    every picture.
    """

    __tablename__ = "menu_images"

    menu_item_id: Mapped[int] = mapped_column(
        ForeignKey("menu_items.id"), primary_key=True
    )
    # Part of the picture's address. A new picture gets a new token, so phones
    # can keep a picture forever and never show an old one.
    token: Mapped[str] = mapped_column(String(64), unique=True)
    jpeg: Mapped[bytes] = mapped_column(LargeBinary)


class PieceChoiceItem(Base):
    """A row here means the customer must choose leg or breast for this item."""

    __tablename__ = "piece_choice_items"

    menu_item_id: Mapped[int] = mapped_column(
        ForeignKey("menu_items.id"), primary_key=True
    )


class SoldOutItem(Base):
    """A row here means this item is sold out at this store only."""

    __tablename__ = "sold_out_items"

    store_id: Mapped[int] = mapped_column(ForeignKey("stores.id"), primary_key=True)
    menu_item_id: Mapped[int] = mapped_column(
        ForeignKey("menu_items.id"), primary_key=True
    )


class Order(Base):
    __tablename__ = "orders"
    __table_args__ = (
        UniqueConstraint("store_id", "order_number", name="one_number_per_store"),
        # Stops a double tap on "Place order" from creating a second order.
        UniqueConstraint("store_id", "idempotency_key", name="one_order_per_checkout"),
        CheckConstraint(
            "status IN ('received', 'preparing', 'ready', 'collected')",
            name="known_status",
        ),
        CheckConstraint("total_cents > 0", name="total_above_zero"),
        Index("orders_by_store_and_status", "store_id", "status"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    store_id: Mapped[int] = mapped_column(ForeignKey("stores.id"))
    order_number: Mapped[int]
    # Random and unguessable. It goes in the customer's tracking link.
    public_token: Mapped[str] = mapped_column(String(64), unique=True)
    # Random key made by the browser, one per checkout.
    idempotency_key: Mapped[str] = mapped_column(String(64))
    customer_name: Mapped[str] = mapped_column(String(40))
    mobile: Mapped[str] = mapped_column(String(20))
    status: Mapped[str] = mapped_column(String(20), default="received")
    total_cents: Mapped[int]
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, default=utc_now)
    preparing_at: Mapped[datetime | None] = mapped_column(UtcDateTime)
    ready_at: Mapped[datetime | None] = mapped_column(UtcDateTime)
    collected_at: Mapped[datetime | None] = mapped_column(UtcDateTime)
    # Filled in if the customer cancelled. "status" then stays "received".
    cancelled_at: Mapped[datetime | None] = mapped_column(UtcDateTime)
    # Filled in if nobody came for it. "status" then stays "ready".
    not_collected_at: Mapped[datetime | None] = mapped_column(UtcDateTime)

    store: Mapped["Store"] = relationship()
    items: Mapped[list["OrderItem"]] = relationship(order_by="OrderItem.id")

    @property
    def order_code(self) -> str:
        """The number people see, such as U-07 at Umhlanga."""
        return f"{self.store.name[0]}-{self.order_number:02d}"

    @property
    def current_status(self) -> str:
        if self.cancelled_at:
            return "cancelled"
        if self.not_collected_at:
            return "not_collected"
        return self.status


class OrderItem(Base):
    """One line of an order.

    The name and price are copied from the menu, so changing the menu later
    does not change old orders.
    """

    __tablename__ = "order_items"
    __table_args__ = (CheckConstraint("quantity > 0", name="quantity_above_zero"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"), index=True)
    menu_item_id: Mapped[int] = mapped_column(ForeignKey("menu_items.id"))
    item_name: Mapped[str] = mapped_column(String(80))
    unit_price_cents: Mapped[int]
    quantity: Mapped[int]

    # None for items without choices, such as chips.
    options: Mapped["OrderItemOptions | None"] = relationship()


class OrderItemOptions(Base):
    """How the customer wants one line of an order made.

    It has its own table because create_all can add a table to a database that
    is already in use, but not a column.
    """

    __tablename__ = "order_item_options"

    order_item_id: Mapped[int] = mapped_column(
        ForeignKey("order_items.id"), primary_key=True
    )
    piece: Mapped[str | None] = mapped_column(String(20))
    flavour: Mapped[str] = mapped_column(String(40))
    extra_basting: Mapped[bool]
    well_done: Mapped[bool]
    note: Mapped[str] = mapped_column(String(100))
