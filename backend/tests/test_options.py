"""Tests for how customers want their chicken made."""

from uuid import uuid4

import pytest
from sqlalchemy import func, select

from app.models import MenuItem, Order


@pytest.fixture
def menu(db):
    """Menu items by name."""
    return {item.name: item for item in db.scalars(select(MenuItem))}


@pytest.fixture
def order(client, menu):
    """A function that orders lines such as ("Half Chicken", 1, {options})."""

    def send(*lines):
        items = []
        for name, quantity, options in lines:
            line = {"menu_item_id": menu[name].id, "quantity": quantity}
            if options is not None:
                line["options"] = options
            items.append(line)
        return client.post(
            "/api/stores/umhlanga/orders",
            json={
                "idempotency_key": str(uuid4()),
                "customer_name": "Thandi",
                "mobile": "0821234567",
                "items": items,
                "expected_total_cents": sum(
                    menu[name].price_cents * quantity for name, quantity, _ in lines
                ),
            },
        )

    return send


def count_orders(db):
    return db.scalar(select(func.count()).select_from(Order))


def test_choices_reach_the_kitchen_and_the_customer(client, order):
    choices = {
        "piece": "Breast",
        "flavour": "Extra Hot Basting",
        "extra_basting": True,
        "well_done": True,
        "note": "Cut in half please",
    }

    placed = order(("Quarter Chicken", 1, choices), ("Large Chips", 1, None))

    assert placed.status_code == 201
    kitchen = client.get("/api/stores/umhlanga/kitchen/orders").json()
    tracking = client.get(f"/api/orders/{placed.json()['public_token']}").json()
    for items in (kitchen["orders"][0]["items"], tracking["items"]):
        assert [item["options"] for item in items] == [choices, None]


def test_one_item_can_be_ordered_in_two_flavours(order):
    response = order(
        ("Half Chicken", 1, {"flavour": "Hot Basting"}),
        ("Half Chicken", 2, {"flavour": "Mild Sprinkle"}),
    )

    assert response.status_code == 201
    assert response.json()["total_cents"] == 3 * 7990
    assert [
        (item["quantity"], item["options"]["flavour"])
        for item in response.json()["items"]
    ] == [(1, "Hot Basting"), (2, "Mild Sprinkle")]


@pytest.mark.parametrize("name", ["Half Chicken", "6 Wings", "Chicken Burger"])
def test_anything_with_chicken_needs_a_flavour(db, order, name):
    response = order((name, 1, None))

    assert response.status_code == 409
    assert response.json()["detail"] == f"Please choose a flavour for {name}."
    assert count_orders(db) == 0


def test_quarter_chicken_needs_leg_or_breast(db, order):
    response = order(("Quarter Chicken", 1, {"flavour": "Hot Basting"}))

    assert response.status_code == 409
    assert "leg or breast" in response.json()["detail"]
    assert count_orders(db) == 0


@pytest.mark.parametrize(
    ("name", "options"),
    [
        ("Half Chicken", {"flavour": "Hot Basting", "piece": "Leg"}),
        ("Large Chips", {"flavour": "Hot Basting"}),
    ],
)
def test_choices_an_item_does_not_have_are_refused(db, order, name, options):
    assert order((name, 1, options)).status_code == 409
    assert count_orders(db) == 0


@pytest.mark.parametrize(
    "bad",
    [
        {"flavour": "Chocolate"},
        {"flavour": None},
        {"piece": "Wing"},
        {"well_done": "yes"},
        {"note": "a" * 101},
        {"price_cents": 1},
        {"extra_basting": True, "flavour": "Hot Sprinkle"},
        {"extra_basting": True, "flavour": "No Basting"},
    ],
)
def test_bad_choices_are_refused(db, order, bad):
    response = order(("Half Chicken", 1, {"flavour": "Hot Basting", **bad}))

    assert response.status_code == 422
    assert count_orders(db) == 0


def test_hidden_characters_in_a_note_become_spaces(order):
    note = " no\x00salt\nplease "

    response = order(("6 Wings", 1, {"flavour": "Hot Basting", "note": note}))

    assert response.status_code == 201
    assert response.json()["items"][0]["options"]["note"] == "no salt please"


def test_menu_says_which_choices_each_item_needs(client):
    menu = client.get("/api/stores/umhlanga/menu").json()

    needs = {
        item["name"]: (item["needs_flavour"], item["needs_piece"])
        for item in menu["items"]
    }
    assert needs["Quarter Chicken"] == (True, True)
    assert needs["Chicken Wrap"] == (True, False)
    assert needs["Coke 440ml"] == (False, False)
    assert menu["pieces"] == ["Leg", "Breast"]
    assert len(menu["flavours"]) == 12


@pytest.mark.parametrize("needs_piece", [True, False])
def test_manager_can_change_whether_an_item_needs_a_piece(client, menu, needs_piece):
    item = menu["Half Chicken" if needs_piece else "Quarter Chicken"]

    response = client.put(
        f"/api/stores/umhlanga/manager/menu/{item.id}",
        json={
            "name": item.name,
            "description": "",
            "category": "Chicken",
            "price_cents": item.price_cents,
            "is_active": True,
            "needs_piece": needs_piece,
        },
    )

    assert response.status_code == 204
    items = client.get("/api/stores/umhlanga/menu").json()["items"]
    changed = next(found for found in items if found["id"] == item.id)
    assert changed["needs_piece"] is needs_piece


def test_only_chicken_can_need_a_piece(client):
    response = client.post(
        "/api/stores/umhlanga/manager/menu",
        json={
            "name": "Slap Chips",
            "description": "",
            "category": "Sides",
            "price_cents": 1000,
            "is_active": True,
            "needs_piece": True,
        },
    )

    assert response.status_code == 422
