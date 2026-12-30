import { ArrowRight, ReceiptText } from "lucide-react";
import { Link } from "react-router";

import { load } from "../storage.js";

// A way back to the order if Thandi closed the tab. There are no accounts, so
// the phone has to remember it.
export default function LastOrderLink() {
  const order = load("last-order");
  if (!order) return null;

  return (
    <Link className="notice last-order" to={`/order/${order.token}`}>
      <ReceiptText aria-hidden="true" />
      <strong>Follow your last order, number {order.number}</strong>
      <ArrowRight aria-hidden="true" />
    </Link>
  );
}
