"""Shapes of the data we send and receive, like ViewModels."""

import re
from collections import Counter
from datetime import date, datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import (
    Base64Bytes,
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

LARGEST_ID = 2_147_483_647  # The biggest whole number a Postgres id can hold.

HIGHEST_PRICE_CENTS = 1_000_000  # R10 000, to catch typing mistakes.

# The browser shrinks pictures first, so a real one is far below this.
LARGEST_IMAGE_BYTES = 200_000

MOST_PER_ITEM = 20

Category = Literal["Chicken", "Burgers", "Sides", "Drinks"]

Piece = Literal["Leg", "Breast"]

# The same list as the Pedros website.
Flavour = Literal[
    "BBQ Basting",
    "Lemon & Herb Basting",
    "Mild Basting",
    "Hot Basting",
    "Extra Hot Basting",
    "No Basting",
    "BBQ Sprinkle",
    "Lemon & Herb Sprinkle",
    "Mild Sprinkle",
    "Hot Sprinkle",
    "Extra Hot Sprinkle",
    "No Sprinkle",
]

# A South African mobile number, written as 082..., 2782... or +2782...
# It uses [0-9] because \d also accepts digits from other alphabets.
SA_MOBILE = re.compile(r"(?:\+27|27|0)([6-8][0-9]{8})")


# ---- What we send and receive ----


class ItemOptions(BaseModel):
    """How the customer wants an item made."""

    model_config = ConfigDict(extra="forbid", from_attributes=True)

    piece: Piece | None = None
    flavour: Flavour
    extra_basting: bool = Field(default=False, strict=True)
    well_done: bool = Field(default=False, strict=True)
    note: str = Field(default="", max_length=100)

    @field_validator("note")
    @classmethod
    def tidy_note(cls, value: str) -> str:
        # Hidden characters, such as line breaks, become spaces. A strange
        # character in a note is no reason to refuse someone's lunch.
        return "".join(char if char.isprintable() else " " for char in value).strip()

    @model_validator(mode="after")
    def check_extra_basting(self):
        has_basting = self.flavour.endswith("Basting") and self.flavour != "No Basting"
        if self.extra_basting and not has_basting:
            raise ValueError("Extra basting needs a basting flavour.")
        return self


# ---- What we send ----


class StoreOut(BaseModel):
    # Lets Pydantic read the values straight from a database object.
    model_config = ConfigDict(from_attributes=True)

    slug: str
    name: str
    address: str | None


class MenuItemOut(BaseModel):
    id: int
    name: str
    description: str
    category: str
    price_cents: int
    image_url: str | None
    sold_out: bool
    needs_flavour: bool
    needs_piece: bool


class MenuOut(BaseModel):
    store: StoreOut
    pieces: list[str]
    flavours: list[str]
    items: list[MenuItemOut]


class OrderItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    item_name: str
    unit_price_cents: int
    quantity: int
    options: ItemOptions | None


class OrderOut(BaseModel):
    """What the customer sees. It leaves out the mobile number on purpose,
    because anyone who is sent the tracking link can open it."""

    model_config = ConfigDict(from_attributes=True)

    public_token: str
    order_code: str
    store: StoreOut
    customer_name: str
    # Read from current_status, but still sent as "status".
    status: str = Field(validation_alias="current_status")
    total_cents: int
    created_at: datetime
    items: list[OrderItemOut]


class KitchenItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    item_name: str
    quantity: int
    options: ItemOptions | None


class KitchenOrderOut(BaseModel):
    """Only what Sipho needs. No prices or customer details, because there are
    no logins and anyone could open this screen."""

    id: int
    order_code: str
    status: str
    waiting_minutes: int
    items: list[KitchenItemOut]


class KitchenOut(BaseModel):
    store: StoreOut
    orders: list[KitchenOrderOut]


class BoardOut(BaseModel):
    """Only order numbers, because everyone in the store can see the TV."""

    store: StoreOut
    preparing: list[str]
    ready: list[str]


class ManagerItemOut(MenuItemOut):
    is_active: bool


class ManagerMenuOut(BaseModel):
    store: StoreOut
    categories: list[str]
    items: list[ManagerItemOut]


class TopItemOut(BaseModel):
    item_name: str
    quantity: int


class SummaryOut(BaseModel):
    from_date: date
    to_date: date
    sales_cents: int
    collected_count: int
    open_count: int
    open_cents: int
    not_collected_count: int
    not_collected_cents: int
    cancelled_count: int
    top_items: list[TopItemOut]


# ---- What we receive. Anything that breaks these rules gets a 422 error. ----


class OrderLineIn(BaseModel):
    # Refuse unknown fields, so a "price" from the browser is an error.
    model_config = ConfigDict(extra="forbid")

    # strict means a real whole number: not "2", 2.0 or true.
    menu_item_id: int = Field(strict=True, ge=1, le=LARGEST_ID)
    quantity: int = Field(strict=True, ge=1, le=MOST_PER_ITEM)
    options: ItemOptions | None = None


class OrderIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # Made by the browser once per checkout, and sent again on every retry.
    idempotency_key: UUID
    customer_name: Annotated[str, Field(max_length=40)]
    mobile: Annotated[str, Field(max_length=20)]
    items: list[OrderLineIn] = Field(min_length=1, max_length=30)
    # The total the customer saw. Only used to notice that prices have changed.
    expected_total_cents: int = Field(strict=True, ge=0)

    @field_validator("customer_name")
    @classmethod
    def check_name(cls, value: str) -> str:
        value = value.strip()
        # isprintable is False for hidden characters, such as line breaks and
        # the zero character that Postgres cannot store.
        if not value.isprintable() or not any(char.isalpha() for char in value):
            raise ValueError("Please enter your first name.")
        return value

    @field_validator("mobile")
    @classmethod
    def check_mobile(cls, value: str) -> str:
        """Accept the usual ways of writing a number, but store just one."""
        match = SA_MOBILE.fullmatch(re.sub(r"[ ()-]", "", value))
        if match is None:
            raise ValueError("Please enter a South African mobile number.")
        return "0" + match.group(1)

    @field_validator("items")
    @classmethod
    def check_quantities(cls, lines: list[OrderLineIn]) -> list[OrderLineIn]:
        # One hot and one mild chicken are two lines with the same item, so
        # the limit must count every line of that item together.
        counts = Counter()
        for line in lines:
            counts[line.menu_item_id] += line.quantity
        if max(counts.values(), default=0) > MOST_PER_ITEM:
            raise ValueError(f"You can order up to {MOST_PER_ITEM} of each item.")
        return lines


class AdvanceIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # The status on the screen when the button was tapped. "collected" is not
    # allowed, because nothing comes after it.
    from_status: Literal["received", "preparing", "ready"]


class MenuItemIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(max_length=80)
    description: str = Field(max_length=200)
    category: Category
    price_cents: int = Field(strict=True)
    is_active: bool = Field(strict=True)
    needs_piece: bool = Field(strict=True)
    # Leave both of these out to keep the picture as it is.
    new_image: Base64Bytes | None = None
    remove_image: bool = Field(default=False, strict=True)

    @field_validator("name", "description")
    @classmethod
    def check_text(cls, value: str) -> str:
        value = value.strip()
        if not value.isprintable():
            raise ValueError("Please use normal text on one line.")
        return value

    @field_validator("name")
    @classmethod
    def check_name_is_filled_in(cls, value: str) -> str:
        if not value:
            raise ValueError("Please enter a name.")
        return value

    @field_validator("price_cents")
    @classmethod
    def check_price(cls, value: int) -> int:
        if not 1 <= value <= HIGHEST_PRICE_CENTS:
            raise ValueError("The price must be between R0.01 and R10 000.")
        return value

    @model_validator(mode="after")
    def check_piece(self):
        if self.needs_piece and self.category != "Chicken":
            raise ValueError("Only chicken can be a leg or a breast.")
        return self

    @field_validator("new_image")
    @classmethod
    def check_image(cls, value: bytes | None) -> bytes | None:
        if value is None:
            return value
        if len(value) > LARGEST_IMAGE_BYTES:
            raise ValueError("That picture is too big.")
        if not value.startswith(b"\xff\xd8\xff"):  # How every JPEG starts.
            raise ValueError("The picture must be a JPEG.")
        return value


class SoldOutIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sold_out: bool = Field(strict=True)
