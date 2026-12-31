import pytest
from sqlalchemy import func, select

from app.models import MenuItem, SoldOutItem, Store
from app.seed import seed_if_empty


def get_items(client, store):
    """The store's menu as a dictionary, so tests can look items up by name."""
    response = client.get(f"/api/stores/{store}/menu")
    assert response.status_code == 200
    return {item["name"]: item for item in response.json()["items"]}


def test_lists_both_stores(client):
    assert client.get("/api/stores").json() == [
        {
            "slug": "pinetown",
            "name": "Pinetown",
            "address": "MC Centre, 36 Josiah Gumede Road, Pinetown, 3610",
        },
        {
            "slug": "umhlanga",
            "name": "Umhlanga",
            "address": "Shop 142, 6 Aurora Drive, Umhlanga, 4319",
        },
    ]


def test_both_stores_share_one_menu_and_price_list(client):
    umhlanga = get_items(client, "umhlanga")
    pinetown = get_items(client, "pinetown")

    assert umhlanga["Half Chicken"]["price_cents"] == 7990
    assert {name: item["price_cents"] for name, item in umhlanga.items()} == {
        name: item["price_cents"] for name, item in pinetown.items()
    }


def test_sold_out_at_one_store_does_not_affect_the_other(client, db):
    chips = db.scalar(select(MenuItem).where(MenuItem.name == "Large Chips"))
    umhlanga = db.scalar(select(Store).where(Store.slug == "umhlanga"))
    db.add(SoldOutItem(store_id=umhlanga.id, menu_item_id=chips.id))
    db.commit()

    assert get_items(client, "umhlanga")["Large Chips"]["sold_out"] is True
    assert get_items(client, "pinetown")["Large Chips"]["sold_out"] is False


def test_hidden_items_are_not_on_the_menu(client, db):
    item = db.scalar(select(MenuItem).where(MenuItem.name == "Coleslaw"))
    item.is_active = False
    db.commit()

    assert "Coleslaw" not in get_items(client, "umhlanga")


def test_unknown_store_is_not_found(client):
    assert client.get("/api/stores/durban/menu").status_code == 404


@pytest.mark.parametrize("bad_slug", ["%00", "UMHLANGA", "a" * 41, "' OR 1=1"])
def test_badly_formed_store_is_refused(client, bad_slug):
    assert client.get(f"/api/stores/{bad_slug}/menu").status_code == 422


def test_seeding_again_does_not_duplicate_or_reset_data(db):
    item = db.scalar(select(MenuItem).where(MenuItem.name == "Half Chicken"))
    item.price_cents = 8500
    db.commit()
    count_before = db.scalar(select(func.count()).select_from(MenuItem))

    seed_if_empty(db)

    assert db.scalar(select(func.count()).select_from(MenuItem)) == count_before
    db.refresh(item)
    assert item.price_cents == 8500
