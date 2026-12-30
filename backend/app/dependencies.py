"""Things routes ask for, like services injected into a controller."""

from typing import Annotated

from fastapi import Depends, HTTPException, Path
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Store

Db = Annotated[Session, Depends(get_db)]


def get_store(
    slug: Annotated[str, Path(pattern="^[a-z-]+$", max_length=40)], db: Db
) -> Store:
    """Find the store named in the URL, or answer 404.

    Every store route uses this, so no route can forget which store it is for.
    """
    store = db.scalar(select(Store).where(Store.slug == slug))
    if store is None:
        raise HTTPException(status_code=404, detail="Store not found.")
    return store


CurrentStore = Annotated[Store, Depends(get_store)]
