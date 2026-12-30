from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.database import choose_database_url
from app.models import Order, SoldOutItem, Store


def test_uses_sqlite_when_no_database_url_is_set():
    assert choose_database_url({}).startswith("sqlite:///")


def test_refuses_to_start_on_render_without_a_database_url():
    with pytest.raises(RuntimeError):
        choose_database_url({"RENDER": "true"})


def test_neon_address_gets_the_driver_name():
    url = choose_database_url({"DATABASE_URL": "postgresql://host/db?sslmode=require"})

    assert url == "postgresql+psycopg://host/db?sslmode=require"


def test_foreign_keys_are_enforced(db):
    db.add(SoldOutItem(store_id=999, menu_item_id=999))

    with pytest.raises(IntegrityError):
        db.commit()


def test_times_are_read_back_as_utc(db):
    store = db.scalar(select(Store).limit(1))
    noon_in_south_africa = datetime(2027, 1, 1, 12, tzinfo=timezone(timedelta(hours=2)))
    order = Order(
        store_id=store.id,
        order_number=1,
        public_token="token",
        idempotency_key="key",
        customer_name="Thandi",
        mobile="0820000000",
        total_cents=100,
        created_at=noon_in_south_africa,
    )
    db.add(order)
    db.commit()
    db.expire_all()  # Forces the next read to come from the database.

    assert order.created_at == datetime(2027, 1, 1, 10, tzinfo=timezone.utc)
