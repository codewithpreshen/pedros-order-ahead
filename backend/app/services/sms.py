"""Tells customers that their order is ready.

This is a stand-in: it prints the SMS to the server console, as the brief asks.
To send real ones, only send_sms has to change, to call an SMS provider.
"""

import sys

from app.models import Order


def send_ready_sms(order: Order) -> None:
    send_sms(
        order.mobile,
        f"Hi {order.customer_name}, your Pedros order {order.order_number} is ready. "
        f"Please collect it at the {order.store.name} counter.",
    )


def send_sms(mobile: str, message: str) -> None:
    # The host keeps what we print, so don't show the whole number.
    line = f"SMS to {mobile[:3]} *** {mobile[-4:]}: {message}"
    # Some consoles can't show every letter, and print would crash. Swap those
    # letters for "?" instead, so a name can never break the kitchen's button.
    encoding = sys.stdout.encoding or "utf-8"
    # flush shows it at once. Otherwise Python may hold it back for a while.
    print(line.encode(encoding, "replace").decode(encoding), flush=True)
