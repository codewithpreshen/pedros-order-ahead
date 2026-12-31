"""Customers can cancel, but only until the kitchen starts cooking."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from fastapi.testclient import TestClient

from app.main import app


def cancel(client, order):
    return client.post(f"/api/orders/{order.public_token}/cancel")


def advance(client, order, from_status):
    return client.post(
        f"/api/stores/umhlanga/kitchen/orders/{order.id}/advance",
        json={"from_status": from_status},
    )


def get_status(client, order):
    return client.get(f"/api/orders/{order.public_token}").json()["status"]


def get_kitchen_ids(client):
    orders = client.get("/api/stores/umhlanga/kitchen/orders").json()["orders"]
    return [order["id"] for order in orders]


def test_cancelled_order_leaves_the_kitchen(client, place_order):
    cancelled = place_order()
    other = place_order()

    response = cancel(client, cancelled)

    assert response.status_code == 200
    assert response.json()["status"] == "cancelled"
    assert get_status(client, cancelled) == "cancelled"
    assert get_kitchen_ids(client) == [other.id]


@pytest.mark.parametrize("status", ["preparing", "ready", "collected"])
def test_too_late_once_the_kitchen_has_started(client, db, place_order, status):
    order = place_order()
    order.status = status
    db.commit()

    response = cancel(client, order)

    assert response.status_code == 409
    assert "already started" in response.json()["detail"]
    assert get_status(client, order) == status


def test_cancelling_twice_is_fine(client, place_order):
    order = place_order()

    assert cancel(client, order).status_code == 200
    assert cancel(client, order).status_code == 200


def test_kitchen_cannot_start_a_cancelled_order(client, db, place_order):
    order = place_order()
    cancel(client, order)

    # The kitchen's screen can be a few seconds old, so Sipho may still tap it.
    response = advance(client, order, "received")

    assert response.json()["status"] == "cancelled"
    # Look at the row too. "cancelled" would hide a status that had moved on.
    db.refresh(order)
    assert order.status == "received"
    assert order.preparing_at is None


def test_cancel_and_start_at_the_same_moment_cannot_both_win(
    client, db, place_order
):
    for _ in range(10):
        order = place_order()
        start_together = Barrier(2)

        def tap(action, *details):
            start_together.wait()
            return action(TestClient(app), order, *details)

        with ThreadPoolExecutor(2) as pool:
            cancelling = pool.submit(tap, cancel)
            starting = pool.submit(tap, advance, "received")

        was_cancelled = cancelling.result().status_code == 200
        assert starting.result().status_code == 200
        db.refresh(order)
        assert (order.cancelled_at is not None) == was_cancelled
        assert (order.preparing_at is not None) == (not was_cancelled)


def test_unknown_order_cannot_be_cancelled(client):
    assert client.post("/api/orders/not-a-real-token/cancel").status_code == 404


def test_cancelled_order_is_counted_apart_from_sales(client, place_order):
    cancel(client, place_order())
    place_order()

    summary = client.get("/api/stores/umhlanga/manager/summary").json()

    assert summary["cancelled_count"] == 1
    assert summary["uncollected_count"] == 1
    assert summary["sales_cents"] == 0
