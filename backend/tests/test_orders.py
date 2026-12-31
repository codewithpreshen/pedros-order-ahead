"""Tests for the ordering rules in the brief."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.main import app
from app.models import MenuItem, Order, OrderItem, SoldOutItem, Store


@pytest.fixture
def menu(db):
    """Menu item ids by name."""
    return {item.name: item.id for item in db.scalars(select(MenuItem))}


@pytest.fixture
def order_data(menu):
    """A valid order: 2 x R79.90 + 1 x R24.90 = R184.70."""
    return {
        "idempotency_key": str(uuid4()),
        "customer_name": "Thandi",
        "mobile": "082 123 4567",
        "items": [
            {
                "menu_item_id": menu["Half Chicken"],
                "quantity": 2,
                "options": {"flavour": "Mild Basting"},
            },
            {"menu_item_id": menu["Regular Chips"], "quantity": 1},
        ],
        "expected_total_cents": 18470,
    }


def place(client, data, store="umhlanga"):
    return client.post(f"/api/stores/{store}/orders", json=data)


def count_orders(db):
    return db.scalar(select(func.count()).select_from(Order))


def mark_sold_out(db, store_slug, item_id):
    store = db.scalar(select(Store).where(Store.slug == store_slug))
    db.add(SoldOutItem(store_id=store.id, menu_item_id=item_id))
    db.commit()


# ---- Placing and following an order ----


def test_places_an_order(client, db, order_data):
    response = place(client, order_data)

    assert response.status_code == 201
    body = response.json()
    assert body["order_code"] == "U-01"
    assert body["status"] == "received"
    assert body["store"]["slug"] == "umhlanga"

    saved = db.scalar(select(Order))
    assert saved.customer_name == "Thandi"
    assert saved.mobile == "0821234567"


def test_customer_can_follow_the_order_with_its_token(client, order_data):
    placed = place(client, order_data).json()

    response = client.get(f"/api/orders/{placed['public_token']}")

    assert response.status_code == 200
    assert response.json() == placed


def test_order_cannot_be_found_by_its_number(client, order_data):
    place(client, order_data)

    assert client.get("/api/orders/1").status_code == 404


def test_customer_reply_never_contains_the_mobile_number(client, order_data):
    assert "1234567" not in place(client, order_data).text


# ---- Totals ----


def test_total_is_worked_out_from_database_prices(client, order_data):
    body = place(client, order_data).json()

    assert body["total_cents"] == 2 * 7990 + 1 * 2490
    assert [item["unit_price_cents"] for item in body["items"]] == [7990, 2490]


def test_a_price_sent_by_the_browser_is_refused(client, db, order_data):
    order_data["items"][0]["price_cents"] = 1

    assert place(client, order_data).status_code == 422
    assert count_orders(db) == 0


def test_a_fake_total_is_refused(client, db, order_data):
    order_data["expected_total_cents"] = 1

    assert place(client, order_data).status_code == 409
    assert count_orders(db) == 0


def test_customer_must_confirm_when_a_price_has_changed(client, db, order_data, menu):
    db.get(MenuItem, menu["Half Chicken"]).price_cents = 8990
    db.commit()

    response = place(client, order_data)

    assert response.status_code == 409
    assert "Prices have changed" in response.json()["detail"]
    assert count_orders(db) == 0


def test_later_menu_changes_do_not_change_old_orders(client, db, order_data, menu):
    placed = place(client, order_data).json()
    item = db.get(MenuItem, menu["Half Chicken"])
    item.price_cents = 9990
    item.name = "New name"
    db.commit()

    assert client.get(f"/api/orders/{placed['public_token']}").json() == placed


# ---- Sold out and removed items ----


def test_sold_out_item_is_refused(client, db, order_data, menu):
    mark_sold_out(db, "umhlanga", menu["Half Chicken"])

    response = place(client, order_data)

    assert response.status_code == 409
    assert response.json()["detail"] == "Sold out at Umhlanga: Half Chicken."
    assert count_orders(db) == 0


def test_sold_out_at_the_other_store_does_not_matter(client, db, order_data, menu):
    mark_sold_out(db, "pinetown", menu["Half Chicken"])

    assert place(client, order_data, "umhlanga").status_code == 201


def test_item_no_longer_on_the_menu_is_refused(client, db, order_data, menu):
    db.get(MenuItem, menu["Half Chicken"]).is_active = False
    db.commit()

    assert place(client, order_data).status_code == 409
    assert count_orders(db) == 0


def test_item_that_never_existed_is_refused(client, db, order_data):
    order_data["items"][0]["menu_item_id"] = 9999

    assert place(client, order_data).status_code == 409
    assert count_orders(db) == 0


# ---- Double taps and retries ----


def test_sending_the_same_order_again_returns_the_first_one(client, db, order_data):
    first = place(client, order_data)
    second = place(client, order_data)

    assert first.status_code == 201
    assert second.status_code == 200
    assert second.json() == first.json()
    assert count_orders(db) == 1


def test_double_taps_at_the_same_moment_create_one_order(client, db, order_data):
    taps = 8
    start_together = Barrier(taps)

    def tap(_):
        start_together.wait()
        return place(TestClient(app), order_data)

    with ThreadPoolExecutor(taps) as pool:
        responses = list(pool.map(tap, range(taps)))

    assert sorted(r.status_code for r in responses) == [200] * 7 + [201]
    assert len({r.json()["public_token"] for r in responses}) == 1
    assert count_orders(db) == 1


def test_different_orders_at_the_same_moment_get_different_numbers(
    client, db, order_data
):
    customers = 8
    start_together = Barrier(customers)

    def order(customer):
        start_together.wait()
        return place(
            TestClient(app),
            {
                **order_data,
                "idempotency_key": str(uuid4()),
                "mobile": f"082000000{customer}",
            },
        )

    with ThreadPoolExecutor(customers) as pool:
        numbers = [r.json()["order_code"] for r in pool.map(order, range(customers))]

    assert sorted(numbers) == [f"U-0{number}" for number in range(1, 9)]


def test_retry_still_works_if_an_item_has_sold_out_since(client, db, order_data, menu):
    first = place(client, order_data)
    mark_sold_out(db, "umhlanga", menu["Half Chicken"])

    retry = place(client, order_data)

    assert retry.status_code == 200
    assert retry.json() == first.json()


def test_database_itself_refuses_a_second_order_with_the_same_key(
    client, db, order_data
):
    """The safety net, in case the check in the code is ever removed."""
    place(client, order_data)
    first = db.scalar(select(Order))
    db.add(
        Order(
            store_id=first.store_id,
            order_number=2,
            public_token="another",
            idempotency_key=first.idempotency_key,
            customer_name="Thandi",
            mobile="0821234567",
            total_cents=100,
        )
    )

    with pytest.raises(IntegrityError):
        db.commit()


# ---- Two stores ----


def test_each_store_has_its_own_orders_and_numbers(client, db, order_data):
    umhlanga = place(client, order_data, "umhlanga")
    # Same key, other store: it must never return Umhlanga's order.
    pinetown = place(client, order_data, "pinetown")

    assert pinetown.status_code == 201
    assert pinetown.json()["store"]["slug"] == "pinetown"
    assert pinetown.json()["public_token"] != umhlanga.json()["public_token"]
    assert umhlanga.json()["order_code"] == "U-01"
    assert pinetown.json()["order_code"] == "P-01"


def test_unknown_store_cannot_take_orders(client, db, order_data):
    assert place(client, order_data, "durban").status_code == 404
    assert count_orders(db) == 0


def test_refused_order_does_not_use_up_a_number(client, order_data):
    place(client, {**order_data, "expected_total_cents": 1})

    assert place(client, order_data).json()["order_code"] == "U-01"


def test_double_tap_does_not_use_up_a_number(client, order_data):
    place(client, order_data)
    place(client, order_data)

    next_order = place(client, {**order_data, "idempotency_key": str(uuid4())})

    assert next_order.json()["order_code"] == "U-02"


# ---- Input checks ----


@pytest.mark.parametrize(
    ("field", "bad_value"),
    [
        ("customer_name", ""),
        ("customer_name", "   "),
        ("customer_name", "12345"),
        ("customer_name", "A" * 41),
        ("customer_name", "Than\x00di"),
        ("customer_name", "Than\ndi"),
        ("customer_name", None),
        ("mobile", ""),
        ("mobile", "12345"),
        ("mobile", "0311234567"),  # A landline.
        ("mobile", "08212345678"),  # One digit too many.
        ("mobile", "082123456७"),  # A digit from another alphabet.
        ("mobile", "0821234567\n"),
        ("idempotency_key", "not-a-uuid"),
        ("items", []),
        ("items", "chicken"),
        ("expected_total_cents", "18470"),
        ("expected_total_cents", -1),
    ],
)
def test_bad_details_are_refused(client, db, order_data, field, bad_value):
    response = place(client, {**order_data, field: bad_value})

    assert response.status_code == 422
    assert response.json()["detail"][0]["field"] == field
    assert count_orders(db) == 0


@pytest.mark.parametrize(
    "missing",
    ["idempotency_key", "customer_name", "mobile", "items", "expected_total_cents"],
)
def test_missing_details_are_refused(client, order_data, missing):
    del order_data[missing]

    assert place(client, order_data).status_code == 422


@pytest.mark.parametrize("quantity", [0, -1, 21, 1.5, 1.0, "2", True, None, 10**30])
def test_bad_quantities_are_refused(client, db, order_data, quantity):
    order_data["items"][0]["quantity"] = quantity

    assert place(client, order_data).status_code == 422
    assert count_orders(db) == 0


@pytest.mark.parametrize("item_id", [0, -1, 2_147_483_648, "1"])
def test_bad_item_ids_are_refused(client, order_data, item_id):
    order_data["items"][0]["menu_item_id"] = item_id

    assert place(client, order_data).status_code == 422


def test_quantity_limit_counts_every_line_of_an_item(client, db, order_data):
    # 19 mild and 2 hot are two lines, but still 21 half chickens.
    mild = {**order_data["items"][0], "quantity": 19}
    hot = {**order_data["items"][0], "options": {"flavour": "Hot Basting"}}
    order_data["items"] = [mild, hot]

    response = place(client, order_data)

    assert response.status_code == 422
    assert response.json()["detail"][0]["message"] == (
        "You can order up to 20 of each item."
    )
    assert count_orders(db) == 0


def test_too_many_lines_are_refused(client, order_data):
    order_data["items"] = [
        {"menu_item_id": number, "quantity": 1} for number in range(1, 32)
    ]

    assert place(client, order_data).status_code == 422


@pytest.mark.parametrize(
    "mobile", ["0821234567", "+27821234567", "27 82 123 4567", "(082) 123-4567"]
)
def test_usual_ways_of_writing_a_mobile_number_work(client, db, order_data, mobile):
    assert place(client, {**order_data, "mobile": mobile}).status_code == 201
    assert db.scalar(select(Order.mobile)) == "0821234567"


@pytest.mark.parametrize("name", ["  Thandi  ", "Zoë", "D'Angelo", "Anne-Marie"])
def test_real_names_are_accepted(client, db, order_data, name):
    assert place(client, {**order_data, "customer_name": name}).status_code == 201
    assert db.scalar(select(Order.customer_name)) == name.strip()


@pytest.mark.parametrize(
    "body",
    [
        "",
        "not json",
        "[]",
        '{"customer_name": "\\ud800"}',  # Half a character: can't be encoded.
        '{"\\ud800": 1}',
        '{"expected_total_cents": NaN}',
    ],
)
def test_broken_requests_get_an_error_not_a_crash(client, body):
    response = client.post(
        "/api/stores/umhlanga/orders",
        content=body,
        headers={"Content-Type": "application/json"},
    )

    assert response.status_code == 422


def test_error_replies_do_not_repeat_the_mobile_number(client, order_data):
    response = place(client, {**order_data, "mobile": "08212345678"})

    assert "08212345678" not in response.text


def test_order_lines_are_saved(client, db, order_data):
    place(client, order_data)

    lines = db.scalars(select(OrderItem).order_by(OrderItem.id)).all()
    assert [(line.item_name, line.quantity) for line in lines] == [
        ("Half Chicken", 2),
        ("Regular Chips", 1),
    ]
