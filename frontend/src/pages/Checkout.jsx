import { ArrowLeft, ShoppingBag } from "lucide-react";
import { useState } from "react";
import { Link, useNavigate } from "react-router";

import { isShownAtField, postJson } from "../api.js";
import Choices from "../components/Choices.jsx";
import ItemPicture from "../components/ItemPicture.jsx";
import LoadingPage from "../components/LoadingPage.jsx";
import Notice from "../components/Notice.jsx";
import QuantityPicker from "../components/QuantityPicker.jsx";
import Suggestions from "../components/Suggestions.jsx";
import TextField from "../components/TextField.jsx";
import TileStrip from "../components/TileStrip.jsx";
import TopBar from "../components/TopBar.jsx";
import { formatRand } from "../money.js";
import { getChoices } from "../options.js";
import { save } from "../storage.js";
import { useApi } from "../useApi.js";
import {
  getCartLines,
  getTotalCents,
  MAX_QUANTITY,
  useCart,
} from "../useCart.js";

export default function Checkout({ slug }) {
  const storePath = `/api/stores/${encodeURIComponent(slug)}`;
  const navigate = useNavigate();
  const cart = useCart(slug);
  const { data: menu, error: menuError, refresh } = useApi(
    `${storePath}/menu`,
    { keepCopy: true },
  );

  const [name, setName] = useState("");
  const [mobile, setMobile] = useState("");
  const [isSending, setIsSending] = useState(false);
  const [error, setError] = useState(null);

  if (!menu) {
    return (
      <LoadingPage
        error={menuError}
        retry={refresh}
        notFoundText="We can't find that store"
      />
    );
  }

  const lines = getCartLines(cart, menu);
  const totalCents = getTotalCents(lines);
  const hasSoldOutItem = lines.some((line) => line.item.sold_out);

  function changeQuantity(key, quantity) {
    cart.setQuantity(key, quantity);
    // The cart is different now, so "sold out" may no longer be true.
    if (error?.status === 409) setError(null);
  }

  async function placeOrder(event) {
    event.preventDefault(); // Stops the browser from reloading the page.
    if (isSending) return;
    setIsSending(true);
    setError(null);

    try {
      const order = await postJson(`${storePath}/orders`, {
        idempotency_key: cart.checkoutKey,
        customer_name: name,
        mobile,
        items: lines.map((line) => ({
          menu_item_id: line.item.id,
          quantity: line.quantity,
          options: line.options,
        })),
        expected_total_cents: totalCents,
      });
      save("last-order", {
        token: order.public_token,
        number: order.order_code,
      });

      // An earlier try may have worked without us hearing back. If the cart
      // was changed after that try, keep it, so that nothing is lost.
      const cartWasChanged = !isSameOrder(order, lines);
      if (cartWasChanged) {
        cart.keepItemsForNewOrder();
      } else {
        cart.clear();
      }
      // replace: the Back button must not return to a finished checkout.
      navigate(`/order/${order.public_token}`, {
        replace: true,
        state: { cartWasChanged },
      });
    } catch (problem) {
      setError(problem);
      setIsSending(false);
      // 409: something sold out or a price changed, so show the new menu.
      if (problem.status === 409) refresh();
    }
  }

  return (
    <>
      <TopBar title={`Your order · ${menu.store.name}`}>
        <Link className="bar-link" to={`/${slug}`}>
          <ArrowLeft aria-hidden="true" size={18} />
          Back to menu
        </Link>
      </TopBar>

      {lines.length === 0 ? (
        <main className="page">
          <div className="message">
            <span className="message-icon">
              <ShoppingBag aria-hidden="true" size={40} />
            </span>
            <p>Your cart is empty.</p>
            <Link className="button" to={`/${slug}`}>
              Browse the menu
            </Link>
          </div>
        </main>
      ) : (
        <main className="page checkout">
          <section className="card">
            <h2>Your meal</h2>
            <ul className="plain-list">
              {lines.map((line) => (
                <CartLine
                  key={line.key}
                  line={line}
                  max={
                    MAX_QUANTITY - cart.quantityOf(line.itemId) + line.quantity
                  }
                  onChange={(quantity) => changeQuantity(line.key, quantity)}
                />
              ))}
            </ul>
            <Suggestions menu={menu} cart={cart} lines={lines} />
            <p className="total">
              <span>Total</span>
              <strong>{formatRand(totalCents)}</strong>
            </p>
          </section>

          <form className="card form" onSubmit={placeOrder}>
            <h2>Your details</h2>
            <TextField
              label="First name"
              value={name}
              onChange={setName}
              problem={error?.fields?.customer_name}
              maxLength={40}
              autoComplete="given-name"
            />
            <TextField
              label="Mobile number"
              hint="For example 082 123 4567"
              value={mobile}
              onChange={setMobile}
              problem={error?.fields?.mobile}
              maxLength={20}
              type="tel"
              autoComplete="tel-national"
            />

            {error && !isShownAtField(error, ["customer_name", "mobile"]) && (
              <Notice isProblem>{getErrorText(error)}</Notice>
            )}
            {menuError && !error && (
              <Notice isProblem>
                No connection. Your cart is saved on this phone, so you can place
                your order when you're back online.
              </Notice>
            )}
            {hasSoldOutItem && (
              <p className="problem">Remove the sold-out item to continue.</p>
            )}
            <button
              className="button wide"
              disabled={isSending || hasSoldOutItem}
            >
              {isSending ? "Placing order…" : "Place order"}
            </button>
            <p className="hint">Pay at the counter when you collect.</p>
          </form>
        </main>
      )}
      <TileStrip />
    </>
  );
}

function CartLine({ line, max, onChange }) {
  const { item, quantity } = line;
  return (
    <li className={item.sold_out ? "cart-line sold-out" : "cart-line"}>
      <ItemPicture url={item.image_url} category={item.category} />
      <div className="cart-line-text">
        <h3>{item.name}</h3>
        <Choices options={line.options} />
        {item.sold_out && <span className="sold-out-label">Sold out</span>}
        <div className="cart-line-buy">
          <span className="price">
            {formatRand(item.price_cents * quantity)}
          </span>
          {item.sold_out ? (
            <button
              className="button small"
              aria-label={`Remove ${item.name}`}
              onClick={() => onChange(0)}
            >
              Remove
            </button>
          ) : (
            <QuantityPicker
              name={item.name}
              quantity={quantity}
              max={max}
              onChange={onChange}
            />
          )}
        </div>
      </div>
    </li>
  );
}

function getErrorText(error) {
  // No answer, or the server failed: the order may or may not exist.
  if (error.status === 0 || error.status >= 500) {
    return (
      "We didn't hear back, so your order may have gone through. Tap " +
      "“Place order” again to check. You won't get two orders."
    );
  }
  // A problem with something that has no box of its own, such as the cart.
  return Object.values(error.fields)[0] ?? error.message;
}

function isSameOrder(order, lines) {
  return (
    order.items.length === lines.length &&
    lines.every((line) =>
      order.items.some(
        (ordered) =>
          ordered.item_name === line.item.name &&
          ordered.quantity === line.quantity &&
          isMadeTheSame(ordered.options, line.options),
      ),
    )
  );
}

function isMadeTheSame(a, b) {
  return (
    getChoices(a).join() === getChoices(b).join() &&
    (a?.note ?? "") === (b?.note ?? "")
  );
}
