"""Shared test setup. pytest loads this file by itself."""

import os
from uuid import uuid4

# Must run before the app is imported. An empty value here stops .env from
# supplying the real one, so tests can never touch the Neon database.
os.environ["DATABASE_URL"] = ""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from app.database import Base, build_engine, get_db
from app.main import app
from app.models import MenuItem, Order
from app.seed import seed_if_empty


@pytest.fixture
def db_sessions(tmp_path):
    """A new, seeded SQLite database for every test."""
    engine = build_engine(f"sqlite:///{(tmp_path / 'test.db').as_posix()}")
    Base.metadata.create_all(engine)
    sessions = sessionmaker(engine)
    with sessions() as session:
        seed_if_empty(session)
    yield sessions
    engine.dispose()


@pytest.fixture
def db(db_sessions):
    """A session for tests that read or change the database directly."""
    with db_sessions() as session:
        yield session


@pytest.fixture
def client(db_sessions):
    """Calls the app, with the real database swapped for the test one."""

    def get_test_db():
        with db_sessions() as session:
            yield session

    app.dependency_overrides[get_db] = get_test_db
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def place_order(client, db):
    """A function that places a small order and returns it from the database."""
    chicken = db.scalar(select(MenuItem).where(MenuItem.name == "Half Chicken"))
    customers = 0

    def place(store="umhlanga"):
        nonlocal customers
        customers += 1  # Everyone has their own number, so nobody looks like spam.
        response = client.post(
            f"/api/stores/{store}/orders",
            json={
                "idempotency_key": str(uuid4()),
                "customer_name": "Thandi",
                "mobile": f"082{customers:03d}4567",
                "items": [
                    {
                        "menu_item_id": chicken.id,
                        "quantity": 2,
                        "options": {"flavour": "Hot Basting"},
                    }
                ],
                "expected_total_cents": 2 * chicken.price_cents,
            },
        )
        token = response.json()["public_token"]
        return db.scalar(select(Order).where(Order.public_token == token))

    return place
