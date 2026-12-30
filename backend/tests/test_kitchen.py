"""Tests for the kitchen screen's rules."""

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.main import app
from app.models import MenuItem, Order, utc_now


@pytest.fixture
def place_order(client, db):
    """A function that places a small order and returns it from the database."""
    chicken = db.scalar(select(MenuItem).where(MenuItem.name == "Half Chicken"))

    def place(store="umhlanga", name="Thandi"):
        response = client.post(
            f"/api/stores/{store}/orders",
            json={
                "idempotency_key": str(uuid4()),
                "customer_name": name,
                "mobile": "0821234567",
                "items": [{"menu_item_id": chicken.id, "quantity": 2}],
                "expected_total_cents": 2 * chicken.price_cents,
            },
        )
        token = response.json()["public_token"]
        return db.scalar(select(Order).where(Order.public_token == token))

    return place


def get_orders(client, store="umhlanga"):
    response = client.get(f"/api/stores/{store}/kitchen/orders")
    assert response.status_code == 200
    return response.json()["orders"]


def advance(client, order_id, from_status, store="umhlanga"):
    return client.post(
        f"/api/stores/{store}/kitchen/orders/{order_id}/advance",
        json={"from_status": from_status},
    )


def test_kitchen_sees_what_to_cook(client, place_order):
    order = place_order()

    assert get_orders(client) == [
        {
            "id": order.id,
            "order_number": 1,
            "customer_name": "Thandi",
            "status": "received",
            "waiting_minutes": 0,
            "items": [{"item_name": "Half Chicken", "quantity": 2}],
        }
    ]


def test_longest_waiting_order_comes_first(client, db, place_order):
    place_order(name="Second")
    first = place_order(name="First")
    first.created_at = utc_now() - timedelta(minutes=12, seconds=30)
    db.commit()

    orders = get_orders(client)

    assert [order["customer_name"] for order in orders] == ["First", "Second"]
    assert orders[0]["waiting_minutes"] == 12


def test_order_moves_along_until_collected(client, db, place_order):
    order = place_order()

    for before, after in [
        ("received", "preparing"),
        ("preparing", "ready"),
        ("ready", "collected"),
    ]:
        response = advance(client, order.id, before)
        assert response.status_code == 200
        assert response.json()["status"] == after
        # The customer's page must show the same thing.
        tracking = client.get(f"/api/orders/{order.public_token}").json()
        assert tracking["status"] == after

    assert get_orders(client) == []
    db.refresh(order)
    assert (
        order.created_at <= order.preparing_at <= order.ready_at <= order.collected_at
    )


def test_double_tap_does_not_skip_a_step(client, place_order):
    order = place_order()

    first = advance(client, order.id, "received")
    second = advance(client, order.id, "received")

    assert first.json()["status"] == second.json()["status"] == "preparing"


def test_taps_at_the_same_moment_move_one_step(client, db, place_order):
    order = place_order()
    taps = 8
    start_together = Barrier(taps)

    def tap(_):
        start_together.wait()
        return advance(TestClient(app), order.id, "received")

    with ThreadPoolExecutor(taps) as pool:
        responses = list(pool.map(tap, range(taps)))

    assert {response.status_code for response in responses} == {200}
    db.refresh(order)
    assert order.status == "preparing"


def test_steps_cannot_be_skipped(client, db, place_order):
    order = place_order()

    advance(client, order.id, "ready")

    db.refresh(order)
    assert order.status == "received"


# ---- Two stores ----


def test_each_kitchen_only_sees_its_own_orders(client, place_order):
    place_order("umhlanga", "Umhlanga customer")
    place_order("pinetown", "Pinetown customer")

    umhlanga = get_orders(client, "umhlanga")
    pinetown = get_orders(client, "pinetown")

    assert [order["customer_name"] for order in umhlanga] == ["Umhlanga customer"]
    assert [order["customer_name"] for order in pinetown] == ["Pinetown customer"]


def test_a_kitchen_cannot_move_the_other_stores_order(client, db, place_order):
    order = place_order("pinetown")

    response = advance(client, order.id, "received", store="umhlanga")

    assert response.status_code == 404
    assert "Thandi" not in response.text
    db.refresh(order)
    assert order.status == "received"


# ---- Input checks ----


def test_unknown_order_is_not_found(client):
    assert advance(client, 9999, "received").status_code == 404


@pytest.mark.parametrize("status", ["collected", "burnt", "", None, 1])
def test_bad_status_is_refused(client, place_order, status):
    assert advance(client, place_order().id, status).status_code == 422


@pytest.mark.parametrize("order_id", [0, -1, 2_147_483_648, "abc"])
def test_bad_order_id_is_refused(client, order_id):
    assert advance(client, order_id, "received").status_code == 422


def test_kitchen_never_sees_mobile_numbers(client, place_order):
    place_order()

    assert "1234567" not in client.get("/api/stores/umhlanga/kitchen/orders").text
