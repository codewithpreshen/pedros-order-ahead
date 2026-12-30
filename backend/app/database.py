"""Database connection, like the DbContext setup in Entity Framework."""

import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker

PROJECT_FOLDER = Path(__file__).resolve().parents[2]
SQLITE_URL = f"sqlite:///{(PROJECT_FOLDER / 'pedros.db').as_posix()}"

# Copies .env into the environment. It never replaces a value that is already
# set, so the settings on Render win.
load_dotenv(PROJECT_FOLDER / ".env")


class Base(DeclarativeBase):
    """Every table class inherits from this."""


def choose_database_url(environment) -> str:
    """Use DATABASE_URL if it is set, otherwise a local SQLite file."""
    url = environment.get("DATABASE_URL", "").strip()

    if not url:
        # Render sets RENDER itself. Its disk is wiped on every restart, so
        # falling back to SQLite there would silently lose orders.
        if environment.get("RENDER"):
            raise RuntimeError("DATABASE_URL must be set on Render.")
        return SQLITE_URL

    # Neon gives a "postgresql://" address. SQLAlchemy also needs the name of
    # the driver we installed, which is psycopg.
    for prefix in ("postgresql://", "postgres://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url.removeprefix(prefix)
    return url


def build_engine(url: str):
    """Create the object that manages database connections."""
    if url.startswith("sqlite"):
        engine = create_engine(url)

        # SQLite ignores foreign keys unless each connection turns them on.
        @event.listens_for(engine, "connect")
        def turn_on_foreign_keys(connection, _record):
            connection.execute("PRAGMA foreign_keys=ON")

        return engine

    return create_engine(
        url,
        # Neon closes connections when it sleeps. This tests a connection
        # before using it and replaces it if it is dead.
        pool_pre_ping=True,
        # Neon's pooled address can move us between connections, so don't
        # rely on statements prepared on an earlier one.
        connect_args={"prepare_threshold": None},
    )


engine = build_engine(choose_database_url(os.environ))
SessionLocal = sessionmaker(engine)


def get_db():
    """Give each request its own session and close it afterwards."""
    with SessionLocal() as session:
        yield session
