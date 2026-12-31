"""Tests for the manager screen's rules."""

from base64 import b64encode
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone
from threading import Barrier

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.main import app
from app.models import MenuImage, MenuItem, SoldOutItem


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
        "needs_piece": False,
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


# ---- Pictures ----

JPEG = b"\xff\xd8\xff" + b"first picture"
OTHER_JPEG = b"\xff\xd8\xff" + b"second picture"


def as_text(image):
    return b64encode(image).decode()


@pytest.fixture
def chips_data(item_data):
    return {**item_data, "name": "Large Chips"}


def test_new_item_can_have_a_picture(client, item_data):
    assert add(client, {**item_data, "new_image": as_text(JPEG)}).status_code == 204

    for store in ("umhlanga", "pinetown"):
        url = customer_items(client, store)["Peri Livers"]["image_url"]
        response = client.get(url)
        assert response.content == JPEG
        assert response.headers["content-type"] == "image/jpeg"
        assert response.headers["x-content-type-options"] == "nosniff"
        assert "immutable" in response.headers["cache-control"]
    assert customer_items(client)["Coleslaw"]["image_url"] is None


def test_picture_can_be_replaced(client, db, chips, chips_data):
    change(client, chips.id, {**chips_data, "new_image": as_text(JPEG)})
    old_url = manager_items(client)["Large Chips"]["image_url"]

    change(client, chips.id, {**chips_data, "new_image": as_text(OTHER_JPEG)})

    # A new address, because phones keep the old picture forever.
    new_url = customer_items(client)["Large Chips"]["image_url"]
    assert new_url != old_url
    assert client.get(new_url).content == OTHER_JPEG
    assert client.get(old_url).status_code == 404
    assert db.scalar(select(func.count()).select_from(MenuImage)) == 1


def test_picture_can_be_removed(client, db, chips, chips_data):
    change(client, chips.id, {**chips_data, "new_image": as_text(JPEG)})

    for _ in range(2):  # Removing a picture that is already gone is harmless.
        data = {**chips_data, "remove_image": True}
        assert change(client, chips.id, data).status_code == 204

    assert customer_items(client)["Large Chips"]["image_url"] is None
    assert db.scalar(select(func.count()).select_from(MenuImage)) == 0


def test_changing_other_details_keeps_the_picture(client, chips, chips_data):
    change(client, chips.id, {**chips_data, "new_image": as_text(JPEG)})
    before = manager_items(client)["Large Chips"]["image_url"]

    change(client, chips.id, {**chips_data, "price_cents": 3990})

    assert manager_items(client)["Large Chips"]["image_url"] == before


@pytest.mark.parametrize(
    "bad_image",
    [
        "",
        "not base64!",
        as_text(b"<svg onload=alert(1)>"),
        as_text(b"\x89PNG\r\n\x1a\n"),
        as_text(JPEG + b"x" * 200_000),
        123,
    ],
)
def test_bad_picture_is_refused_and_nothing_is_saved(
    client, chips, chips_data, bad_image
):
    data = {**chips_data, "price_cents": 100, "new_image": bad_image}
    response = change(client, chips.id, data)

    assert response.status_code == 422
    assert response.json()["detail"][0]["field"] == "new_image"
    item = manager_items(client)["Large Chips"]
    assert (item["price_cents"], item["image_url"]) == (3490, None)


def test_picture_is_not_saved_when_the_name_is_taken(client, db, chips, item_data):
    data = {**item_data, "name": "Coleslaw", "new_image": as_text(JPEG)}

    assert change(client, chips.id, data).status_code == 409
    assert db.scalar(select(func.count()).select_from(MenuImage)) == 0


def test_unknown_picture_is_not_found(client):
    assert client.get("/api/menu-images/nothing-here").status_code == 404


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


# ---- Sales summary. Every test order is 2 x Half Chicken = R159.80. ----


def get_summary(client, from_date=None, to_date=None, store="umhlanga"):
    dates = {"from_date": from_date, "to_date": to_date}
    response = client.get(
        f"/api/stores/{store}/manager/summary",
        params={name: day for name, day in dates.items() if day},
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
    assert summary["open_count"] == 2
    assert summary["open_cents"] == 2 * 15980
    assert summary["top_items"] == [{"item_name": "Half Chicken", "quantity": 4}]


def test_summary_only_includes_this_store(client, db, place_order):
    orders = [place_order(store) for store in ("umhlanga", "pinetown", "pinetown")]
    set_statuses(db, orders, ["collected", "collected", "ready"])

    umhlanga = get_summary(client, store="umhlanga")
    pinetown = get_summary(client, store="pinetown")

    assert (umhlanga["collected_count"], umhlanga["open_count"]) == (1, 0)
    assert (pinetown["collected_count"], pinetown["open_count"]) == (1, 1)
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
        d: get_summary(client, d, d)["collected_count"]
        for d in ("2026-12-29", "2026-12-30", "2026-12-31", "2027-01-01")
    }

    assert [d for d, count in counts.items() if count == 1] == [day]


def test_day_without_orders_is_all_zeros(client):
    assert get_summary(client, "2026-01-01", "2026-01-01") == {
        "from_date": "2026-01-01",
        "to_date": "2026-01-01",
        "sales_cents": 0,
        "collected_count": 0,
        "open_count": 0,
        "open_cents": 0,
        "not_collected_count": 0,
        "not_collected_cents": 0,
        "cancelled_count": 0,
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


def test_range_adds_up_every_day_from_first_to_last(client, db, place_order):
    # Each time is in UTC. South Africa is two hours ahead.
    placed_at = [
        datetime(2026, 12, 28, 21, 59, 59),  # Last second of the 28th: too early.
        datetime(2026, 12, 28, 22, 0, 0),  # First second of the 29th.
        datetime(2026, 12, 30, 10, 0, 0),
        datetime(2026, 12, 30, 11, 0, 0),  # Not collected.
        datetime(2026, 12, 31, 21, 59, 59),  # Last second of the 31st.
        datetime(2026, 12, 31, 22, 0, 0),  # First second of 1 January: too late.
    ]
    orders = [place_order() for _ in placed_at]
    for order, time in zip(orders, placed_at, strict=True):
        order.status = "collected"
        order.created_at = time.replace(tzinfo=timezone.utc)
    orders[3].status = "ready"
    db.commit()

    assert get_summary(client, "2026-12-29", "2026-12-31") == {
        "from_date": "2026-12-29",
        "to_date": "2026-12-31",
        "sales_cents": 3 * 15980,
        "collected_count": 3,
        "open_count": 1,
        "open_cents": 15980,
        "not_collected_count": 0,
        "not_collected_cents": 0,
        "cancelled_count": 0,
        "top_items": [{"item_name": "Half Chicken", "quantity": 6}],
    }


def test_missing_dates_are_filled_in(client, monkeypatch):
    today = date(2026, 12, 31)
    monkeypatch.setattr("app.routers.manager.today_in_south_africa", lambda: today)

    def get_dates(*dates):
        summary = get_summary(client, *dates)
        return summary["from_date"], summary["to_date"]

    assert get_dates() == ("2026-12-31", "2026-12-31")
    assert get_dates("2026-12-01") == ("2026-12-01", "2026-12-31")
    assert get_dates(None, "2026-12-05") == ("2026-12-05", "2026-12-05")


def test_from_date_after_to_date_is_refused(client):
    response = client.get(
        "/api/stores/umhlanga/manager/summary",
        params={"from_date": "2026-12-31", "to_date": "2026-12-30"},
    )

    assert response.status_code == 422


@pytest.mark.parametrize("name", ["from_date", "to_date"])
@pytest.mark.parametrize(
    "day", ["", "yesterday", "2026-02-30", "0001-01-01", "9999-12-31"]
)
def test_bad_date_is_refused(client, name, day):
    dates = {"from_date": "2026-12-30", "to_date": "2026-12-30", name: day}
    response = client.get("/api/stores/umhlanga/manager/summary", params=dates)

    assert response.status_code == 422
    # The problem must be the date itself, not the order of the two dates.
    assert response.json()["detail"][0]["field"] == name
