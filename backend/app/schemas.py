"""Shapes of the data we send and receive, like ViewModels."""

import re
from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

LARGEST_ID = 2_147_483_647  # The biggest whole number a Postgres id can hold.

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
