"""Tests for the collection board on the TV."""

from datetime import timedelta

from app.models import utc_now


def get_board(client, store="umhlanga"):
    response = client.get(f"/api/stores/{store}/board")
    assert response.status_code == 200
    return response.json()


def move(client, order, *from_statuses):
    for status in from_statuses:
        client.post(
            f"/api/stores/{order.store.slug}/kitchen/orders/{order.id}/advance",
            json={"from_status": status},
        )


def test_order_moves_across_the_board_and_then_leaves(client, place_order):
    order = place_order()
    shown = []

    for status in ["received", "preparing", "ready"]:
        board = get_board(client)
        shown.append((board["preparing"], board["ready"]))
        move(client, order, status)
    board = get_board(client)
    shown.append((board["preparing"], board["ready"]))

    # Nothing yet, being made, ready, and gone once it is collected.
    assert shown == [([], []), (["U-01"], []), ([], ["U-01"]), ([], [])]


def test_board_shows_only_numbers(client, place_order):
    """Everyone in the store can see the TV, so no names or meals."""
    move(client, place_order(), "received")

    board = get_board(client)

    assert set(board) == {"store", "preparing", "ready"}
    assert board["preparing"] == ["U-01"]


def test_longest_waiting_is_made_first_and_newest_ready_shows_first(
    client, place_order
):
    orders = [place_order() for _ in range(4)]
    move(client, orders[1], "received")
    move(client, orders[0], "received")
    move(client, orders[2], "received", "preparing")
    move(client, orders[3], "received", "preparing")

    board = get_board(client)

    assert board["preparing"] == ["U-01", "U-02"]
    assert board["ready"] == ["U-04", "U-03"]


def test_no_show_leaves_the_tv_but_not_the_kitchen(client, db, place_order):
    order = place_order()
    move(client, order, "received", "preparing")
    db.refresh(order)
    order.ready_at = utc_now() - timedelta(hours=1, minutes=1)
    db.commit()

    assert get_board(client)["ready"] == []
    kitchen = client.get("/api/stores/umhlanga/kitchen/orders").json()
    assert [shown["order_code"] for shown in kitchen["orders"]] == ["U-01"]


def test_each_store_has_its_own_board(client, place_order):
    move(client, place_order("pinetown"), "received")

    assert get_board(client, "pinetown")["preparing"] == ["P-01"]
    assert get_board(client, "umhlanga")["preparing"] == []
    assert client.get("/api/stores/durban/board").status_code == 404
