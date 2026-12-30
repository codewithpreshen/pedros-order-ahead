"""Tests for the manager screen's rules."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from threading import Barrier

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.main import app
from app.models import MenuItem, SoldOutItem


@pytest.fixture
def chips(db):
    return db.scalar(select(MenuItem).where(MenuItem.name == "Large Chips"))


@pytest.fixture
def item_data():
    return {
        "name": "Peri Livers",
        "description": "With a roll",
        "category": "Sides",
        "price_cents": 4500,
        "is_active": True,
    }


def manager_items(client, store="umhlanga"):
    response = client.get(f"/api/stores/{store}/manager/menu")
    assert response.status_code == 200
    return {item["name"]: item for item in response.json()["items"]}


def customer_items(client, store="umhlanga"):
    items = client.get(f"/api/stores/{store}/menu").json()["items"]
    return {item["name"]: item for item in items}


def add(client, data):
    return client.post("/api/stores/umhlanga/manager/menu", json=data)


def change(client, item_id, data):
    return client.put(f"/api/stores/umhlanga/manager/menu/{item_id}", json=data)


def set_sold_out(client, item_id, sold_out, store="umhlanga"):
    return client.put(
        f"/api/stores/{store}/manager/menu/{item_id}/sold-out",
        json={"sold_out": sold_out},
    )


# ---- Menu ----


def test_new_item_appears_at_both_stores(client, item_data):
    assert add(client, item_data).status_code == 204

    for store in ("umhlanga", "pinetown"):
        assert customer_items(client, store)["Peri Livers"]["price_cents"] == 4500


def test_price_change_applies_to_both_stores(client, chips, item_data):
    data = {**item_data, "name": "Large Chips", "price_cents": 3990}

    assert change(client, chips.id, data).status_code == 204

    for store in ("umhlanga", "pinetown"):
        assert customer_items(client, store)["Large Chips"]["price_cents"] == 3990


def test_hidden_item_can_only_be_seen_by_the_manager(client, chips, item_data):
    change(client, chips.id, {**item_data, "name": "Large Chips", "is_active": False})

    assert "Large Chips" not in customer_items(client)
    assert manager_items(client)["Large Chips"]["is_active"] is False


@pytest.mark.parametrize("name", ["Large Chips", "large chips", "  Large Chips "])
def test_two_items_cannot_have_the_same_name(client, db, item_data, name):
    before = db.scalar(select(func.count()).select_from(MenuItem))

    assert add(client, {**item_data, "name": name}).status_code == 409
    assert db.scalar(select(func.count()).select_from(MenuItem)) == before


def test_item_cannot_take_another_items_name(client, chips, item_data):
    data = {**item_data, "name": "Coleslaw"}

    assert change(client, chips.id, data).status_code == 409
    assert "Large Chips" in manager_items(client)


@pytest.mark.parametrize(
    ("field", "bad_value"),
    [
        ("name", ""),
        ("name", "   "),
        ("name", "A" * 81),
        ("name", "Chips\x00"),
        ("description", "A" * 201),
        ("description", "Two\nlines"),
        ("category", "Pizza"),
        ("price_cents", 0),
        ("price_cents", -100),
        ("price_cents", 1_000_001),
        ("price_cents", 45.5),
        ("price_cents", "4500"),
        ("price_cents", True),
        ("price_cents", None),
        ("is_active", "yes"),
    ],
)
def test_bad_item_details_are_refused(client, chips, item_data, field, bad_value):
    data = {**item_data, field: bad_value}

    for response in (add(client, data), change(client, chips.id, data)):
        assert response.status_code == 422
        assert response.json()["detail"][0]["field"] == field
    assert manager_items(client)["Large Chips"]["price_cents"] == 3490


def test_unknown_item_or_store_is_not_found(client, item_data):
    assert change(client, 9999, item_data).status_code == 404
    assert set_sold_out(client, 9999, True).status_code == 404
    assert client.get("/api/stores/durban/manager/menu").status_code == 404
    assert client.get("/api/stores/durban/manager/summary").status_code == 404


# ---- Sold out ----


def test_sold_out_only_affects_this_store(client, chips):
    assert set_sold_out(client, chips.id, True, "umhlanga").status_code == 204

    for items in (manager_items, customer_items):
        assert items(client, "umhlanga")["Large Chips"]["sold_out"] is True
        assert items(client, "pinetown")["Large Chips"]["sold_out"] is False


def test_back_on_sale_only_affects_this_store(client, chips):
    set_sold_out(client, chips.id, True, "umhlanga")
    set_sold_out(client, chips.id, True, "pinetown")

    set_sold_out(client, chips.id, False, "umhlanga")

    assert customer_items(client, "umhlanga")["Large Chips"]["sold_out"] is False
    assert customer_items(client, "pinetown")["Large Chips"]["sold_out"] is True


@pytest.mark.parametrize("sold_out", [True, False])
def test_repeating_a_sold_out_tap_is_harmless(client, chips, sold_out):
    assert set_sold_out(client, chips.id, sold_out).status_code == 204
    assert set_sold_out(client, chips.id, sold_out).status_code == 204

    assert manager_items(client)["Large Chips"]["sold_out"] is sold_out


def test_sold_out_taps_at_the_same_moment_do_not_crash(client, db, chips):
    taps = 8
    start_together = Barrier(taps)
    item_id = chips.id

    def tap(_):
        start_together.wait()
        return set_sold_out(TestClient(app), item_id, True).status_code

    with ThreadPoolExecutor(taps) as pool:
        assert set(pool.map(tap, range(taps))) == {204}

    rows = select(SoldOutItem).where(SoldOutItem.menu_item_id == item_id)
    assert len(db.scalars(rows).all()) == 1


@pytest.mark.parametrize("bad_value", ["true", 1, None])
def test_bad_sold_out_value_is_refused(client, chips, bad_value):
    assert set_sold_out(client, chips.id, bad_value).status_code == 422


# ---- Day summary. Every test order is 2 x Half Chicken = R159.80. ----


def get_summary(client, day=None, store="umhlanga"):
    response = client.get(
        f"/api/stores/{store}/manager/summary", params={"date": day} if day else {}
    )
    assert response.status_code == 200
    return response.json()


def set_statuses(db, orders, statuses):
    for order, status in zip(orders, statuses, strict=True):
        order.status = status
    db.commit()


def test_only_collected_orders_count_as_sales(client, db, place_order):
    orders = [place_order() for _ in range(4)]
    set_statuses(db, orders, ["collected", "collected", "received", "ready"])

    summary = get_summary(client)

    assert summary["sales_cents"] == 2 * 15980
    assert summary["collected_count"] == 2
    assert summary["uncollected_count"] == 2
    assert summary["uncollected_cents"] == 2 * 15980
    assert summary["top_items"] == [{"item_name": "Half Chicken", "quantity": 4}]


def test_summary_only_includes_this_store(client, db, place_order):
    orders = [place_order(store) for store in ("umhlanga", "pinetown", "pinetown")]
    set_statuses(db, orders, ["collected", "collected", "ready"])

    umhlanga = get_summary(client, store="umhlanga")
    pinetown = get_summary(client, store="pinetown")

    assert (umhlanga["collected_count"], umhlanga["uncollected_count"]) == (1, 0)
    assert (pinetown["collected_count"], pinetown["uncollected_count"]) == (1, 1)
    assert umhlanga["top_items"][0]["quantity"] == 2


@pytest.mark.parametrize(
    ("placed_at_utc", "day"),
    [
        (datetime(2026, 12, 30, 21, 59, 59), "2026-12-30"),  # 23:59:59 at home.
        (datetime(2026, 12, 30, 22, 0, 0), "2026-12-31"),  # Midnight at home.
    ],
)
def test_day_starts_at_midnight_in_south_africa(
    client, db, place_order, placed_at_utc, day
):
    order = place_order()
    order.status = "collected"
    order.created_at = placed_at_utc.replace(tzinfo=timezone.utc)
    db.commit()

    counts = {
        d: get_summary(client, d)["collected_count"]
        for d in ("2026-12-29", "2026-12-30", "2026-12-31", "2027-01-01")
    }

    assert [d for d, count in counts.items() if count == 1] == [day]


def test_day_without_orders_is_all_zeros(client):
    assert get_summary(client, "2026-01-01") == {
        "date": "2026-01-01",
        "sales_cents": 0,
        "collected_count": 0,
        "uncollected_count": 0,
        "uncollected_cents": 0,
        "top_items": [],
    }


def test_price_change_does_not_change_past_sales(client, db, place_order, item_data):
    order = place_order()
    order.status = "collected"
    db.commit()
    chicken = db.scalar(select(MenuItem).where(MenuItem.name == "Half Chicken"))
    data = {**item_data, "name": "Half Chicken", "price_cents": 9990}

    assert change(client, chicken.id, data).status_code == 204

    assert get_summary(client)["sales_cents"] == 15980


@pytest.mark.parametrize("day", ["yesterday", "2026-02-30", "0001-01-01", "9999-12-31"])
def test_bad_date_is_refused(client, day):
    response = client.get(f"/api/stores/umhlanga/manager/summary?date={day}")

    assert response.status_code == 422
