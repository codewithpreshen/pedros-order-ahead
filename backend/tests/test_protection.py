"""Tests for the rules that stop spam, floods and other sites."""

import asyncio
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier
from uuid import uuid4

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.main import app
from app.models import MenuItem, Order, utc_now
from app.protection import LARGEST_REQUEST_BYTES, LimitRequestSize


@pytest.fixture
def order(db):
    """A function that orders a drink with a certain mobile number."""
    water = db.scalar(select(MenuItem).where(MenuItem.name == "Still Water 500ml"))
    item_id, price = water.id, water.price_cents

    def send(client, mobile="0821234567", store="umhlanga", key=None):
        return client.post(
            f"/api/stores/{store}/orders",
            json={
                "idempotency_key": key or str(uuid4()),
                "customer_name": "Thandi",
                "mobile": mobile,
                "items": [{"menu_item_id": item_id, "quantity": 1}],
                "expected_total_cents": price,
            },
        )

    return send


# ---- Too many orders ----


def test_fourth_order_from_one_number_is_refused(client, db, order):
    assert [order(client).status_code for _ in range(3)] == [201] * 3

    # Writing the same number in another way makes no difference.
    refused = order(client, mobile="+27 82 123 4567")

    assert refused.status_code == 429
    assert "already has 3 orders" in refused.json()["detail"]
    assert db.scalar(select(func.count()).select_from(Order)) == 3


def test_other_customers_and_the_other_store_are_not_affected(client, order):
    for _ in range(3):
        order(client)

    assert order(client, mobile="0830000000").status_code == 201
    assert order(client, store="pinetown").status_code == 201


def test_retrying_the_third_order_still_returns_it(client, order):
    order(client)
    order(client)
    first = order(client, key="6f0d3c0e-6c1c-4a53-9a0e-111111111111")

    retry = order(client, key="6f0d3c0e-6c1c-4a53-9a0e-111111111111")

    assert retry.status_code == 200
    assert retry.json() == first.json()


def test_cancelling_does_not_make_room_for_more_spam(client, order):
    for _ in range(3):
        token = order(client).json()["public_token"]
        assert client.post(f"/api/orders/{token}/cancel").status_code == 200

    assert order(client).status_code == 429


@pytest.mark.parametrize("reason", ["collected", "an hour old"])
def test_customer_can_order_again(client, db, order, reason):
    for _ in range(3):
        order(client)
    oldest = db.scalar(select(Order).limit(1))
    if reason == "collected":
        oldest.status = "collected"
    else:
        oldest.created_at = utc_now() - timedelta(hours=1, minutes=1)
    db.commit()

    assert order(client).status_code == 201


def test_orders_at_the_same_moment_cannot_slip_past(client, db, order):
    taps = 8
    start_together = Barrier(taps)

    def tap(_):
        start_together.wait()
        return order(TestClient(app)).status_code

    with ThreadPoolExecutor(taps) as pool:
        statuses = list(pool.map(tap, range(taps)))

    assert sorted(statuses) == [201] * 3 + [429] * 5


# ---- Requests that are too big ----


def test_request_that_is_too_big_is_refused(client):
    response = client.post(
        "/api/stores/umhlanga/orders", content=b"x" * (LARGEST_REQUEST_BYTES + 1)
    )

    assert response.status_code == 413


def test_we_stop_reading_as_soon_as_it_is_too_big():
    """TestClient sends everything at once, so this calls the check directly."""
    pieces_read = 0

    async def huge_upload():
        nonlocal pieces_read
        pieces_read += 1
        return {"type": "http.request", "body": b"x" * 100_000, "more_body": pieces_read < 50}

    async def read_everything(_scope, receive, _send):
        while (await receive())["more_body"]:
            pass

    with pytest.raises(HTTPException) as refused:
        asyncio.run(LimitRequestSize(read_everything)({}, huge_upload, None))

    assert refused.value.status_code == 413
    assert pieces_read == 5  # 400 KB is allowed, so the fifth is too much.


# ---- Security headers ----


@pytest.mark.parametrize(
    "path", ["/health", "/api/stores", "/api/nothing-here", "/api/orders/unknown"]
)
def test_every_reply_has_the_security_headers(client, path):
    headers = client.get(path).headers

    assert "frame-ancestors 'none'" in headers["content-security-policy"]
    assert headers["x-frame-options"] == "DENY"
    assert headers["referrer-policy"] == "no-referrer"
    assert headers["x-content-type-options"] == "nosniff"
    assert "max-age" in headers["strict-transport-security"]


def test_api_docs_page_can_still_load_its_scripts(client):
    headers = client.get("/docs").headers

    assert "content-security-policy" not in headers
    assert headers["x-frame-options"] == "DENY"
