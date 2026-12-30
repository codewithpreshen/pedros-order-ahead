import { useEffect } from "react";
import { Link, useLocation, useParams } from "react-router";

import LoadingOrError from "../components/LoadingOrError.jsx";
import { formatRand } from "../money.js";
import { useApi } from "../useApi.js";

const REFRESH_MS = 8000;

const STEPS = [
  { status: "received", label: "Order received" },
  { status: "preparing", label: "On the grill" },
  { status: "ready", label: "Ready to collect" },
  { status: "collected", label: "Collected" },
];

const HEADLINES = {
  received: "We've got your order",
  preparing: "Your order is being made",
  ready: "Walk to the counter now",
  collected: "Enjoy your meal!",
};

export default function OrderStatus() {
  const { token } = useParams();
  const location = useLocation();
  const { data: order, error, refresh } = useApi(
    `/api/orders/${encodeURIComponent(token)}`,
    { refreshMs: REFRESH_MS, isFinished: isCollected },
  );

  // Also show the news in the tab's title.
  const headline = order && HEADLINES[order.status];
  useEffect(() => {
    if (!headline) return;
    document.title = headline;
    return () => {
      document.title = "Pedros Order-Ahead";
    };
  }, [headline]);

  if (!order) {
    return (
      <main className="page">
        <LoadingOrError
          error={error}
          retry={refresh}
          notFoundText="We can't find that order"
        />
      </main>
    );
  }

  const currentStep = STEPS.findIndex((step) => step.status === order.status);

  return (
    <main className="page">
      {location.state?.cartWasChanged && (
        <p className="notice">
          Your earlier order had already gone through, so this is what we're
          making. Your changed cart is still saved if you want to order more.
        </p>
      )}

      <div className={`status-card ${order.status}`}>
        <p>
          {order.customer_name}, your order at {order.store.name}
        </p>
        <p className="order-number">{order.order_number}</p>
        <h1 aria-live="polite">{headline}</h1>
      </div>

      {error && (
        <p className="problem" role="status">
          No connection. This may be out of date, but we'll keep trying.
        </p>
      )}

      <ol className="steps">
        {STEPS.map((step, index) => (
          <li
            key={step.status}
            className={index <= currentStep ? "done" : ""}
            aria-current={index === currentStep ? "step" : undefined}
          >
            {step.label}
          </li>
        ))}
      </ol>

      <h2>What you ordered</h2>
      <ul className="plain-list">
        {order.items.map((item) => (
          <li key={item.item_name} className="item-row">
            <span>
              {item.quantity} × {item.item_name}
            </span>
            <span>{formatRand(item.unit_price_cents * item.quantity)}</span>
          </li>
        ))}
      </ul>
      <p className="total">
        <span>Total to pay at the counter</span>
        <strong>{formatRand(order.total_cents)}</strong>
      </p>

      <Link to={`/${order.store.slug}`}>Back to the menu</Link>
    </main>
  );
}

function isCollected(order) {
  return order.status === "collected";
}
