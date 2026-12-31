"""Starting point of the app, like Program.cs in ASP.NET."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.gzip import GZipMiddleware

from app import models  # noqa: F401  (loads the tables so create_all sees them)
from app.database import Base, SessionLocal, add_missing_columns, engine
from app.errors import add_error_handlers
from app.frontend import serve_frontend
from app.protection import add_protection
from app.routers import board, customer, kitchen, manager
from app.seed import add_store_addresses, seed_if_empty


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Code before "yield" runs once, when the server starts."""
    Base.metadata.create_all(engine)  # Only creates tables that are missing.
    add_missing_columns(engine)
    with SessionLocal() as db:
        seed_if_empty(db)
        add_store_addresses(db)
    yield


app = FastAPI(title="Pedros Order-Ahead", lifespan=lifespan)
app.add_middleware(GZipMiddleware)  # Smaller downloads on patchy mobile data.
add_protection(app)
add_error_handlers(app)
app.include_router(customer.router)
app.include_router(kitchen.router)
app.include_router(board.router)
app.include_router(manager.router)


@app.get("/health")
def health():
    """Tell the host the app is running.

    This must never touch the database. The host calls it often, and each
    query would keep the free Neon database awake and use up its hours.
    """
    return {"status": "ok"}


serve_frontend(app)  # Must stay last. See the note inside.
