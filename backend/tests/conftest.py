"""Shared test setup. pytest loads this file by itself."""

import os

# Must run before the app is imported. An empty value here stops .env from
# supplying the real one, so tests can never touch the Neon database.
os.environ["DATABASE_URL"] = ""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from app.database import Base, build_engine, get_db
from app.main import app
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
