"""Tests for the "your order is ready" SMS, which is printed to the console."""

import io
import sys
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.sms import send_sms


def advance(client, order, from_status, store="umhlanga"):
    return client.post(
        f"/api/stores/{store}/kitchen/orders/{order.id}/advance",
        json={"from_status": from_status},
    )


@pytest.fixture
def cooking_order(client, place_order):
    order = place_order()
    advance(client, order, "received")
    return order


def test_sms_is_sent_only_when_the_order_is_ready(client, place_order, capsys):
    order = place_order()
    advance(client, order, "received")
    assert "SMS" not in capsys.readouterr().out

    advance(client, order, "preparing")
    assert capsys.readouterr().out == (
        "SMS to 082 *** 4567: Hi Thandi, your Pedros order U-01 is ready. "
        "Please collect it at the Umhlanga counter.\n"
    )

    advance(client, order, "ready")
    assert "SMS" not in capsys.readouterr().out


def test_double_tap_sends_one_sms(client, cooking_order, capsys):
    taps = 8
    start_together = Barrier(taps)

    def tap(_):
        start_together.wait()
        return advance(TestClient(app), cooking_order, "preparing")

    with ThreadPoolExecutor(taps) as pool:
        responses = list(pool.map(tap, range(taps)))

    assert {response.status_code for response in responses} == {200}
    assert capsys.readouterr().out.count("SMS to") == 1


def test_other_store_cannot_send_the_sms(client, cooking_order, capsys):
    response = advance(client, cooking_order, "preparing", store="pinetown")

    assert response.status_code == 404
    assert "SMS" not in capsys.readouterr().out


def test_letters_the_console_cannot_show_do_not_crash(monkeypatch):
    console = io.TextIOWrapper(io.BytesIO(), encoding="cp1252")
    monkeypatch.setattr(sys, "stdout", console)

    send_sms("0821234567", "Hi Zoë 李")

    assert console.buffer.getvalue().decode("cp1252").strip() == (
        "SMS to 082 *** 4567: Hi Zoë ?"
    )
