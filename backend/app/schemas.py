"""Shapes of the data we send and receive, like ViewModels."""

import re
from datetime import date, datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import Base64Bytes, BaseModel, ConfigDict, Field, field_validator

LARGEST_ID = 2_147_483_647  # The biggest whole number a Postgres id can hold.

HIGHEST_PRICE_CENTS = 1_000_000  # R10 000, to catch typing mistakes.

# The browser shrinks pictures first, so a real one is far below this.
LARGEST_IMAGE_BYTES = 200_000

Category = Literal["Chicken", "Burgers", "Sides", "Drinks"]

# A South African mobile number, written as 082..., 2782... or +2782...
# It uses [0-9] because \d also accepts digits from other alphabets.
SA_MOBILE = re.compile(r"(?:\+27|27|0)([6-8][0-9]{8})")


# ---- What we send ----


class StoreOut(BaseModel):
    # Lets Pydantic read the values straight from a database object.
    model_config = ConfigDict(from_attributes=True)

    slug: str
    name: str


class MenuItemOut(BaseModel):
    id: int
    name: str
    description: str
    category: str
    price_cents: int
    image_url: str | None
    sold_out: bool


class MenuOut(BaseModel):
    store: StoreOut
    items: list[MenuItemOut]


class OrderItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    item_name: str
    unit_price_cents: int
    quantity: int


class OrderOut(BaseModel):
    """What the customer sees. It leaves out the mobile number on purpose,
    because anyone who is sent the tracking link can open it."""

    model_config = ConfigDict(from_attributes=True)

    public_token: str
    order_number: int
    store: StoreOut
    customer_name: str
    status: str
    total_cents: int
    created_at: datetime
    items: list[OrderItemOut]


class KitchenItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    item_name: str
    quantity: int


class KitchenOrderOut(BaseModel):
    """Only what Sipho needs. No prices or mobile numbers, because there are no
    logins and anyone could open this screen."""

    id: int
    order_number: int
    customer_name: str
    status: str
    waiting_minutes: int
    items: list[KitchenItemOut]


class KitchenOut(BaseModel):
    store: StoreOut
    orders: list[KitchenOrderOut]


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
    uncollected_count: int
    uncollected_cents: int
    top_items: list[TopItemOut]


# ---- What we receive. Anything that breaks these rules gets a 422 error. ----


class OrderLineIn(BaseModel):
    # Refuse unknown fields, so a "price" from the browser is an error.
    model_config = ConfigDict(extra="forbid")

    # strict means a real whole number: not "2", 2.0 or true.
    menu_item_id: int = Field(strict=True, ge=1, le=LARGEST_ID)
    quantity: int = Field(strict=True, ge=1, le=20)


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
    def check_no_repeats(cls, lines: list[OrderLineIn]) -> list[OrderLineIn]:
        # Repeated lines could be used to get around the quantity limit.
        if len({line.menu_item_id for line in lines}) != len(lines):
            raise ValueError("Each item can only be listed once.")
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
