import { Clock, WifiOff } from "lucide-react";
import { useState } from "react";

import { postJson } from "../api.js";
import LoadingPage from "../components/LoadingPage.jsx";
import TopBar from "../components/TopBar.jsx";
import { useApi } from "../useApi.js";

const REFRESH_MS = 5000;
const LOCK_MS = 1000;
const LATE_MINUTES = 15;

const BUTTON_TEXT = {
  received: "Start cooking",
  preparing: "Mark as ready",
  ready: "Mark as collected",
};

const STATUS_TEXT = {
  received: "Not started",
  preparing: "In progress",
  ready: "Ready",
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
      <LoadingPage
        error={error}
        retry={refresh}
        notFoundText="We can't find that store"
      />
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
      <TopBar title={`Kitchen · ${kitchen.store.name}`} isWide />

      {error && (
        <p className="alarm" role="alert">
          <WifiOff aria-hidden="true" size={32} />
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
        {title} <span className="order-count">{orders.length}</span>
      </h2>
      {orders.length === 0 && <p className="kitchen-empty">{emptyText}</p>}
      <ul className="plain-list tickets">
        {orders.map((order) => (
          <li key={order.id} className={`ticket ${order.status}`}>
            <div className="ticket-top">
              <strong className="ticket-number">
                <small>Order</small> {order.order_number}
              </strong>
              <span className="ticket-status">{STATUS_TEXT[order.status]}</span>
              <WaitingTime order={order} />
            </div>
            <ul className="plain-list ticket-items">
              {order.items.map((item) => (
                <li key={item.item_name}>
                  <strong>{item.quantity}×</strong> {item.item_name}
                </li>
              ))}
            </ul>
            <button
              className="button"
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

function WaitingTime({ order }) {
  // A ready order is waiting for the customer, not for Sipho.
  const isLate =
    order.status !== "ready" && order.waiting_minutes >= LATE_MINUTES;
  return (
    <span className={isLate ? "ticket-time late" : "ticket-time"}>
      {!isLate && <Clock aria-hidden="true" size={20} strokeWidth={2.5} />}
      {formatWaiting(order.waiting_minutes)}
    </span>
  );
}

function formatWaiting(minutes) {
  if (minutes < 1) return "Just in";
  if (minutes < 60) return `${minutes} min`;
  return `${Math.floor(minutes / 60)}h ${minutes % 60}m`;
}
