"""Starting point of the app, like Program.cs in ASP.NET."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.gzip import GZipMiddleware

from app import models  # noqa: F401  (loads the tables so create_all sees them)
from app.database import Base, SessionLocal, engine
from app.errors import add_error_handlers
from app.frontend import serve_frontend
from app.routers import customer, kitchen, manager
from app.seed import seed_if_empty


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Code before "yield" runs once, when the server starts."""
    Base.metadata.create_all(engine)  # Only creates tables that are missing.
    with SessionLocal() as db:
        seed_if_empty(db)
    yield


app = FastAPI(title="Pedros Order-Ahead", lifespan=lifespan)
app.add_middleware(GZipMiddleware)  # Smaller downloads on patchy mobile data.
add_error_handlers(app)
app.include_router(customer.router)
app.include_router(kitchen.router)
app.include_router(manager.router)


@app.get("/health")
def health():
    """Tell the host the app is running.

    This must never touch the database. The host calls it often, and each
    query would keep the free Neon database awake and use up its hours.
    """
    return {"status": "ok"}


serve_frontend(app)  # Must stay last. See the note inside.
