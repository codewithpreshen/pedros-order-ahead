"""Shapes of the data we send and receive, like ViewModels."""

from pydantic import BaseModel, ConfigDict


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
