import { ChevronDown, Clock, WifiOff } from "lucide-react";
import { useState } from "react";

import { postJson } from "../api.js";
import LoadingPage from "../components/LoadingPage.jsx";
import TopBar from "../components/TopBar.jsx";
import { getChoices } from "../options.js";
import { useApi } from "../useApi.js";

const REFRESH_MS = 5000;
const LOCK_MS = 1000;
const LATE_MINUTES = 15;

const BUTTON_TEXT = {
  received: "Start cooking",
  preparing: "Mark as ready",
  ready: "Mark as collected",
};

export default function Kitchen({ slug }) {
  const ordersPath = `/api/stores/${encodeURIComponent(slug)}/kitchen/orders`;
  const { data: kitchen, error, refresh } = useApi(ordersPath, {
    refreshMs: REFRESH_MS,
  });
  const [isLocked, setIsLocked] = useState(false);
  const [tapFailed, setTapFailed] = useState(false);
  const [cancelledCode, setCancelledCode] = useState(null);
  const [askingId, setAskingId] = useState(null); // "Nobody came for ...?"

  if (!kitchen) {
    return (
      <LoadingPage
        error={error}
        retry={refresh}
        notFoundText="We can't find that store"
      />
    );
  }

  // After a tap, another button can move under Sipho's finger. Locking every
  // button for a second stops a double tap from doing something he didn't mean.
  async function lockWhile(action) {
    setIsLocked(true);
    const lockTime = new Promise((resolve) => setTimeout(resolve, LOCK_MS));
    await action();
    await lockTime;
    setIsLocked(false);
  }

  function moveAlong(order) {
    return sendTap(order, "advance", { from_status: order.status });
  }

  function askIfNobodyCame(order) {
    return lockWhile(() => setAskingId(order.id));
  }

  function closeNoShow(order) {
    return sendTap(order, "not-collected");
  }

  function sendTap(order, action, data) {
    return lockWhile(async () => {
      setTapFailed(false);
      setCancelledCode(null);
      try {
        const moved = await postJson(`${ordersPath}/${order.id}/${action}`, data);
        // The customer cancelled just before the tap. Say why it disappears.
        if (moved.status === "cancelled") setCancelledCode(order.order_code);
        setAskingId(null);
      } catch {
        setTapFailed(true);
      }
      refresh();
    });
  }

  // The server sends the longest waiting first, so every list has that order.
  const withStatus = (status) =>
    kitchen.orders.filter((order) => order.status === status);
  const upNext = withStatus("received");
  const cooking = withStatus("preparing");
  const toCollect = withStatus("ready");

  function moveButton(order) {
    return (
      <button
        className="button"
        aria-label={`${BUTTON_TEXT[order.status]}, order ${order.order_code}`}
        disabled={isLocked}
        onClick={() => moveAlong(order)}
      >
        {BUTTON_TEXT[order.status]}
      </button>
    );
  }

  return (
    <>
      <TopBar title={`Kitchen · ${kitchen.store.name}`} isWide>
        {/* Always in view, even when a long order pushes the list down. */}
        <button
          className="next-count"
          onClick={() => document.getElementById("up-next").scrollIntoView()}
        >
          Up next: {upNext.length}
        </button>
      </TopBar>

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
      {cancelledCode && (
        <p className="alarm" role="alert">
          The customer cancelled {cancelledCode}. Don't make it.
        </p>
      )}

      <main className="kitchen">
        <div className="kitchen-cook">
          <Section title="Cooking now" orders={cooking}>
            <ul className="plain-list tickets">
              {cooking.map((order) => (
                <li key={order.id} className="ticket">
                  <div className="ticket-top">
                    <OrderNumber order={order} />
                    <WaitingTime order={order} />
                  </div>
                  <TicketItems items={order.items} />
                  {moveButton(order)}
                </li>
              ))}
            </ul>
          </Section>
          <Section id="up-next" title="Up next" orders={upNext}>
            <ul className="plain-list queue">
              {upNext.map((order) => (
                <li key={order.id} className="queue-row">
                  {/* Tap the row to see how to make it, without starting it. */}
                  <details>
                    <summary>
                      <OrderNumber order={order} />
                      <span className="queue-items">
                        {summarise(order.items)}
                      </span>
                      <WaitingTime order={order} />
                      <ChevronDown aria-hidden="true" />
                    </summary>
                    <TicketItems items={order.items} />
                  </details>
                  {moveButton(order)}
                </li>
              ))}
            </ul>
          </Section>
        </div>
        <Section title="To collect" orders={toCollect}>
          <ul className="plain-list queue">
            {toCollect.map((order) => (
              <li key={order.id} className="queue-row ready">
                <OrderNumber order={order} />
                {askingId === order.id ? (
                  <NoShowQuestion
                    order={order}
                    isLocked={isLocked}
                    onYes={() => closeNoShow(order)}
                    onNo={() => setAskingId(null)}
                  />
                ) : (
                  <>
                    {moveButton(order)}
                    <button
                      className="no-show"
                      aria-label={`Not collected, order ${order.order_code}`}
                      disabled={isLocked}
                      onClick={() => askIfNobodyCame(order)}
                    >
                      Not collected
                    </button>
                  </>
                )}
              </li>
            ))}
          </ul>
        </Section>
      </main>
    </>
  );
}

// Both buttons are locked for the first second, so a double tap on "Not
// collected" can't also say yes. The safe answer is the bright one.
function NoShowQuestion({ order, isLocked, onYes, onNo }) {
  return (
    <div className="no-show-question" role="group">
      <p>
        <strong>Nobody came for {order.order_code}?</strong>
      </p>
      <button className="button plain" disabled={isLocked} onClick={onYes}>
        Yes, remove it
      </button>
      <button className="button" disabled={isLocked} onClick={onNo}>
        Keep it
      </button>
    </div>
  );
}

function Section({ id, title, orders, children }) {
  return (
    <section id={id}>
      <h2>
        {title} <span className="order-count">{orders.length}</span>
      </h2>
      {orders.length > 0 ? children : <p className="kitchen-empty">Nothing here</p>}
    </section>
  );
}

function OrderNumber({ order }) {
  return (
    <strong className="ticket-number">
      <small>Order</small> {order.order_code}
    </strong>
  );
}

function TicketItems({ items }) {
  return (
    <ul className="plain-list ticket-items">
      {items.map((item, index) => (
        <li key={index}>
          <strong>{item.quantity}×</strong> {item.item_name}
          {item.options && (
            <span className="ticket-choices">
              {getChoices(item.options).map((choice) => (
                <span key={choice} className={getChoiceStyle(choice)}>
                  {choice}
                </span>
              ))}
            </span>
          )}
          {item.options?.note && (
            <span className="ticket-note">{item.options.note}</span>
          )}
        </li>
      ))}
    </ul>
  );
}

// Hot is red. What the grill must do differently is black.
function getChoiceStyle(choice) {
  if (/\bhot\b/i.test(choice)) return "choice hot";
  if (choice === "Extra basting" || choice === "Well done") {
    return "choice special";
  }
  return "choice";
}

// For example "2× Half Chicken, Large Chips".
function summarise(items) {
  return items
    .map((item) =>
      item.quantity > 1 ? `${item.quantity}× ${item.item_name}` : item.item_name,
    )
    .join(", ");
}

function WaitingTime({ order }) {
  const isLate = order.waiting_minutes >= LATE_MINUTES;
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
