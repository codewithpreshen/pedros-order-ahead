import { Link } from "react-router";

import { load } from "../storage.js";

// A way back to the order if Thandi closed the tab. There are no accounts, so
// the phone has to remember it.
export default function LastOrderLink() {
  const order = load("last-order");
  if (!order) return null;

  return (
    <Link className="notice" to={`/order/${order.token}`}>
      Follow your last order, number {order.number}
    </Link>
  );
}
