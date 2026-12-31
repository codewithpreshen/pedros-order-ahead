"""Sipho can close a ready order that nobody came for."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def ready_order(db, place_order):
    def make():
        order = place_order()
        order.status = "ready"
        db.commit()
        # Load it again now. Otherwise the first use of order.id does that, and
        # two threads must never share this database session.
        db.refresh(order)
        return order

    return make


def not_collected(client, order, store="umhlanga"):
    return client.post(f"/api/stores/{store}/kitchen/orders/{order.id}/not-collected")


def collect(client, order):
    return client.post(
        f"/api/stores/umhlanga/kitchen/orders/{order.id}/advance",
        json={"from_status": "ready"},
    )


def get_summary(client):
    return client.get("/api/stores/umhlanga/manager/summary").json()


def test_no_show_leaves_the_kitchen_and_the_customer_is_told(client, ready_order):
    no_show, other = ready_order(), ready_order()

    assert not_collected(client, no_show).json()["status"] == "not_collected"

    kitchen = client.get("/api/stores/umhlanga/kitchen/orders").json()["orders"]
    assert [order["id"] for order in kitchen] == [other.id]
    page = client.get(f"/api/orders/{no_show.public_token}").json()
    assert page["status"] == "not_collected"


def test_no_show_leaves_the_tv(client, place_order):
    order = place_order()
    for status in ["received", "preparing"]:
        client.post(
            f"/api/stores/umhlanga/kitchen/orders/{order.id}/advance",
            json={"from_status": status},
        )
    assert client.get("/api/stores/umhlanga/board").json()["ready"] == ["U-01"]

    not_collected(client, order)

    assert client.get("/api/stores/umhlanga/board").json()["ready"] == []


def test_no_show_is_never_a_sale(client, ready_order):
    not_collected(client, ready_order())
    collect(client, ready_order())
    ready_order()

    summary = get_summary(client)

    # Every test order is R159.80, and there is one of each kind.
    assert (summary["collected_count"], summary["sales_cents"]) == (1, 15980)
    assert summary["not_collected_count"] == 1
    assert summary["not_collected_cents"] == 15980
    assert (summary["open_count"], summary["open_cents"]) == (1, 15980)
    assert summary["top_items"] == [{"item_name": "Half Chicken", "quantity": 2}]


@pytest.mark.parametrize("status", ["received", "preparing", "collected"])
def test_only_a_ready_order_can_be_a_no_show(client, db, place_order, status):
    order = place_order()
    order.status = status
    db.commit()

    assert not_collected(client, order).json()["status"] == status
    db.refresh(order)
    assert order.not_collected_at is None


def test_collected_and_not_collected_at_the_same_moment(client, db, ready_order):
    for _ in range(10):
        order = ready_order()
        start_together = Barrier(2)

        def tap(action):
            start_together.wait()
            return action(TestClient(app), order).status_code

        with ThreadPoolExecutor(2) as pool:
            assert list(pool.map(tap, [collect, not_collected])) == [200, 200]

        db.refresh(order)
        # Look at both columns, because one could hide the other.
        was_collected = order.status == "collected"
        assert (order.collected_at is not None) == was_collected
        assert (order.not_collected_at is not None) == (not was_collected)


def test_other_store_cannot_close_the_order(client, db, ready_order):
    order = ready_order()

    assert not_collected(client, order, "pinetown").status_code == 404
    db.refresh(order)
    assert order.not_collected_at is None


def test_no_shows_still_count_as_spam(client, db, ready_order):
    order = ready_order()
    others = [ready_order(), ready_order()]
    for other in others:
        other.mobile = order.mobile
    db.commit()
    for no_show in [order, *others]:
        not_collected(client, no_show)

    menu = client.get("/api/stores/umhlanga/menu").json()["items"]
    chips = next(item for item in menu if item["name"] == "Regular Chips")
    response = client.post(
        "/api/stores/umhlanga/orders",
        json={
            "idempotency_key": "6f0d3c0e-6c1c-4a53-9a0e-222222222222",
            "customer_name": "Prank",
            "mobile": order.mobile,
            "items": [{"menu_item_id": chips["id"], "quantity": 1}],
            "expected_total_cents": chips["price_cents"],
        },
    )

    assert response.status_code == 429
