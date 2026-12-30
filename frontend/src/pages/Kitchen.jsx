import { useState } from "react";

import { postJson } from "../api.js";
import LoadingOrError from "../components/LoadingOrError.jsx";
import { useApi } from "../useApi.js";

const REFRESH_MS = 5000;
const LOCK_MS = 1000;

const BUTTON_TEXT = {
  received: "Start cooking",
  preparing: "Ready",
  ready: "Collected",
};

export default function Kitchen({ slug }) {
  const ordersPath = `/api/stores/${encodeURIComponent(slug)}/kitchen/orders`;
  const { data: kitchen, error, refresh } = useApi(ordersPath, {
    refreshMs: REFRESH_MS,
  });
  const [isLocked, setIsLocked] = useState(false);
  const [tapFailed, setTapFailed] = useState(false);

  if (!kitchen) {
    return (
      <main className="page">
        <LoadingOrError
          error={error}
          retry={refresh}
          notFoundText="We can't find that store"
        />
      </main>
    );
  }

  async function moveAlong(order) {
    // After a tap, another button can move under Sipho's finger. Locking every
    // button for a second stops a double tap from moving the wrong order.
    setIsLocked(true);
    setTapFailed(false);
    const lockTime = new Promise((resolve) => setTimeout(resolve, LOCK_MS));

    try {
      await postJson(`${ordersPath}/${order.id}/advance`, {
        from_status: order.status,
      });
    } catch {
      setTapFailed(true);
    }
    refresh();
    await lockTime;
    setIsLocked(false);
  }

  const toCook = kitchen.orders.filter((order) => order.status !== "ready");
  const toCollect = kitchen.orders.filter((order) => order.status === "ready");

  return (
    <>
      <header className="top-bar">
        <h1>Kitchen · {kitchen.store.name}</h1>
      </header>

      {error && (
        <p className="alarm" role="alert">
          NO CONNECTION. New orders may be missing.
        </p>
      )}
      {tapFailed && !error && (
        <p className="alarm" role="alert">
          That tap didn't work. Please tap again.
        </p>
      )}

      <main className="kitchen">
        <OrderColumn
          title="To cook"
          emptyText="Nothing to cook"
          orders={toCook}
          isLocked={isLocked}
          onMoveAlong={moveAlong}
        />
        <OrderColumn
          title="To collect"
          emptyText="Nothing to collect"
          orders={toCollect}
          isLocked={isLocked}
          onMoveAlong={moveAlong}
        />
      </main>
    </>
  );
}

function OrderColumn({ title, emptyText, orders, isLocked, onMoveAlong }) {
  return (
    <section>
      <h2>
        {title} ({orders.length})
      </h2>
      {orders.length === 0 && <p className="hint">{emptyText}</p>}
      <ul className="plain-list">
        {orders.map((order) => (
          <li key={order.id} className={`kitchen-card ${order.status}`}>
            <div className="kitchen-card-top">
              <strong className="kitchen-number">{order.order_number}</strong>
              <span>{order.customer_name}</span>
              <span>{order.waiting_minutes} min</span>
            </div>
            <ul className="plain-list kitchen-items">
              {order.items.map((item) => (
                <li key={item.item_name}>
                  <strong>{item.quantity}×</strong> {item.item_name}
                </li>
              ))}
            </ul>
            <button
              className="button wide"
              aria-label={`${BUTTON_TEXT[order.status]}, order ${order.order_number}`}
              disabled={isLocked}
              onClick={() => onMoveAlong(order)}
            >
              {BUTTON_TEXT[order.status]}
            </button>
          </li>
        ))}
      </ul>
    </section>
  );
}
