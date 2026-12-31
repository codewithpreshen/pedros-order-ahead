import { ArrowLeft, Check } from "lucide-react";
import { useEffect, useState } from "react";
import { Link, useLocation, useParams } from "react-router";

import { postJson } from "../api.js";
import Choices from "../components/Choices.jsx";
import LoadingPage from "../components/LoadingPage.jsx";
import Notice from "../components/Notice.jsx";
import TileStrip from "../components/TileStrip.jsx";
import TopBar from "../components/TopBar.jsx";
import { formatRand } from "../money.js";
import { forget, load } from "../storage.js";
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
  cancelled: "Your order is cancelled",
  not_collected: "Still coming? Please ask at the counter",
};

// Finishes the sentence "Thandi, your order at Umhlanga ..."
const PROGRESS = {
  received: "has been sent to the kitchen",
  preparing: "is on the grill",
  ready: "is ready to collect",
  collected: "has been collected",
  cancelled: "won't be made",
  not_collected: "wasn't collected",
};

export default function OrderStatus() {
  const { token } = useParams();
  const location = useLocation();
  const orderPath = `/api/orders/${encodeURIComponent(token)}`;
  const { data: order, error, refresh } = useApi(orderPath, {
    refreshMs: REFRESH_MS,
    isFinished: isOver,
    keepCopy: true,
  });

  // Also show the news in the tab's title.
  const headline = order && HEADLINES[order.status];
  useEffect(() => {
    if (!headline) return;
    document.title = headline;
    return () => {
      document.title = "Pedros Order-Ahead";
    };
  }, [headline]);

  // Once it's over, stop offering "Follow your last order". Thandi may
  // have placed a newer order since, and that one must be kept.
  const isDone = order ? isOver(order) : false;
  useEffect(() => {
    if (isDone && load("last-order")?.token === token) forget("last-order");
  }, [isDone, token]);

  if (!order) {
    return (
      <LoadingPage
        error={error}
        retry={refresh}
        notFoundText="We can't find that order"
      />
    );
  }

  const isCancelled = order.status === "cancelled";
  const isClosed = isCancelled || order.status === "not_collected";
  const currentStep = STEPS.findIndex((step) => step.status === order.status);

  return (
    <>
      <TopBar>
        <Link className="bar-link" to={`/${order.store.slug}`}>
          <ArrowLeft aria-hidden="true" size={18} />
          Back to menu
        </Link>
      </TopBar>

      <main className="page narrow">
        {location.state?.cartWasChanged && (
          <Notice>
            Your earlier order had already gone through, so this is what we're
            making. Your changed cart is still saved if you want to order more.
          </Notice>
        )}

        <div className={`status-card ${order.status}`}>
          <p>
            {order.customer_name}, your order at {order.store.name}{" "}
            {PROGRESS[order.status]}
          </p>
          <p className="order-number">{order.order_code}</p>
          <h1 aria-live="polite">{headline}</h1>
        </div>

        {error && (
          <Notice isProblem>
            No connection. This may be out of date, but we'll keep trying.
          </Notice>
        )}

        {isClosed ? (
          <Link className="button wide" to={`/${order.store.slug}`}>
            Start a new order
          </Link>
        ) : (
          <ol className="plain-list steps">
            {STEPS.map((step, index) => (
              <li
                key={step.status}
                className={index <= currentStep ? "done" : ""}
                aria-current={index === currentStep ? "step" : undefined}
              >
                <span className="step-dot">
                  {index <= currentStep ? (
                    <Check aria-hidden="true" size={18} strokeWidth={3} />
                  ) : (
                    index + 1
                  )}
                </span>
                {step.label}
              </li>
            ))}
          </ol>
        )}

        <section className="card">
          <h2>What you ordered</h2>
          <ul className="plain-list receipt">
            {order.items.map((item, index) => (
              <li key={index}>
                <span>
                  <strong>{item.quantity} ×</strong> {item.item_name}
                  <Choices options={item.options} />
                </span>
                <span>
                  {formatRand(item.unit_price_cents * item.quantity)}
                </span>
              </li>
            ))}
          </ul>
          <p className="total">
            <span>{isCancelled ? "Nothing to pay" : "Pay at the counter"}</span>
            <strong>{formatRand(isCancelled ? 0 : order.total_cents)}</strong>
          </p>
        </section>

        <CancelOrder
          orderPath={orderPath}
          canCancel={order.status === "received"}
          refresh={refresh}
        />
      </main>
      <TileStrip />
    </>
  );
}

// The server has the final say, because the kitchen may start at any moment.
function CancelOrder({ orderPath, canCancel, refresh }) {
  const [isAsking, setIsAsking] = useState(false);
  const [isSending, setIsSending] = useState(false);
  const [problem, setProblem] = useState(null);

  async function cancelOrder() {
    setIsSending(true);
    setProblem(null);
    try {
      await postJson(`${orderPath}/cancel`);
    } catch (error) {
      setProblem(error.message);
    }
    setIsSending(false);
    setIsAsking(false);
    refresh(); // Show what the server says now, whether it worked or not.
  }

  return (
    <div className="cancel-order">
      {problem && <Notice isProblem>{problem}</Notice>}
      {canCancel && !isAsking && (
        <>
          <button className="button plain" onClick={() => setIsAsking(true)}>
            Cancel order
          </button>
          <p className="hint">You can cancel until we start cooking.</p>
        </>
      )}
      {canCancel && isAsking && (
        <>
          <p>
            <strong>Cancel this order?</strong>
          </p>
          <div className="button-row">
            <button
              className="button"
              disabled={isSending}
              onClick={cancelOrder}
            >
              {isSending ? "Cancelling…" : "Yes, cancel it"}
            </button>
            <button
              className="button plain"
              disabled={isSending}
              onClick={() => setIsAsking(false)}
            >
              Keep my order
            </button>
          </div>
        </>
      )}
    </div>
  );
}

// Nothing more will happen to this order.
function isOver(order) {
  return ["collected", "cancelled", "not_collected"].includes(order.status);
}
