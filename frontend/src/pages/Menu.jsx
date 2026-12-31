import { ArrowRight, MapPin, Plus, ShoppingBag } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router";

import Hero from "../components/Hero.jsx";
import ItemPicture from "../components/ItemPicture.jsx";
import LastOrderLink from "../components/LastOrderLink.jsx";
import LoadingPage from "../components/LoadingPage.jsx";
import OptionsPanel from "../components/OptionsPanel.jsx";
import Notice from "../components/Notice.jsx";
import QuantityPicker from "../components/QuantityPicker.jsx";
import TileStrip from "../components/TileStrip.jsx";
import TopBar from "../components/TopBar.jsx";
import { formatRand } from "../money.js";
import { useApi } from "../useApi.js";
import { getCartLines, getTotalCents, MAX_QUANTITY, useCart } from "../useCart.js";

export default function Menu({ slug }) {
  const cart = useCart(slug);
  const { data: menu, error, refresh } = useApi(
    `/api/stores/${encodeURIComponent(slug)}/menu`,
    { keepCopy: true },
  );

  const [choosing, setChoosing] = useState(null); // The item in the panel.

  if (!menu) {
    return (
      <LoadingPage
        error={error}
        retry={refresh}
        notFoundText="We can't find that store"
      />
    );
  }

  const lines = getCartLines(cart, menu);
  const itemCount = lines.reduce((count, line) => count + line.quantity, 0);
  const groups = groupByCategory(menu.items);

  return (
    <>
      <TopBar>
        <Link className="bar-link" to="/">
          <MapPin aria-hidden="true" size={18} />
          Change store
        </Link>
      </TopBar>
      <Hero tag="Order and collect" title={`Pedros ${menu.store.name}`} />
      <CategoryNav categories={groups.map(([category]) => category)} />

      <main className="page">
        {error && (
          <Notice isProblem>
            No connection. This is the menu from earlier, so prices and sold-out
            items may have changed. We'll check again when you're back online.
          </Notice>
        )}
        <LastOrderLink />
        {groups.map(([category, items]) => (
          <section key={category} id={category} className="menu-section">
            <h2>{category}</h2>
            <ul className="plain-list menu-grid">
              {items.map((item) => (
                <MenuItem
                  key={item.id}
                  item={item}
                  cart={cart}
                  onChoose={() => setChoosing(item)}
                />
              ))}
            </ul>
          </section>
        ))}
      </main>
      <TileStrip />
      {choosing && (
        <OptionsPanel
          item={choosing}
          menu={menu}
          cart={cart}
          onClose={() => setChoosing(null)}
        />
      )}

      {itemCount > 0 && (
        <div className="cart-bar">
          <Link className="button yellow wide" to={`/${slug}/cart`}>
            <ShoppingBag aria-hidden="true" />
            View cart ({itemCount}) · {formatRand(getTotalCents(lines))}
            <ArrowRight aria-hidden="true" />
          </Link>
        </div>
      )}
    </>
  );
}

// Buttons, not links, so jumping around doesn't fill up the Back button.
function CategoryNav({ categories }) {
  return (
    <nav className="category-nav" aria-label="Menu categories">
      {categories.map((category) => (
        <button
          key={category}
          onClick={() => document.getElementById(category).scrollIntoView()}
        >
          {category}
        </button>
      ))}
    </nav>
  );
}

function MenuItem({ item, cart, onChoose }) {
  const quantity = cart.quantityOf(item.id);
  const line = cart.lines.find((other) => other.itemId === item.id);
  return (
    <li className={item.sold_out ? "card menu-card sold-out" : "card menu-card"}>
      <ItemPicture url={item.image_url} category={item.category} />
      <div className="menu-card-text">
        <h3>{item.name}</h3>
        {item.description && <p className="hint">{item.description}</p>}
      </div>
      <div className="menu-card-buy">
        <span>
          <span className="price">{formatRand(item.price_cents)}</span>
          {item.needs_flavour && quantity > 0 && (
            <span className="hint in-cart">{quantity} in cart</span>
          )}
        </span>
        <BuyButton
          item={item}
          quantity={quantity}
          onChoose={onChoose}
          onChange={(wanted) =>
            line ? cart.setQuantity(line.key, wanted) : cart.add(item.id)
          }
        />
      </div>
    </li>
  );
}

function BuyButton({ item, quantity, onChoose, onChange }) {
  if (item.sold_out) {
    return <span className="sold-out-label">Sold out</span>;
  }
  // Every chicken can be made differently, so "Add" always asks how.
  if (item.needs_flavour) {
    return (
      <button
        className="button small"
        aria-label={`Add ${item.name}`}
        disabled={quantity >= MAX_QUANTITY}
        onClick={onChoose}
      >
        <Plus aria-hidden="true" size={18} strokeWidth={3} />
        Add
      </button>
    );
  }
  return (
    <QuantityPicker name={item.name} quantity={quantity} onChange={onChange} />
  );
}

// Returns [["Chicken", [items]], ["Burgers", [items]], ...] in menu order.
function groupByCategory(items) {
  const groups = new Map();
  for (const item of items) {
    if (!groups.has(item.category)) {
      groups.set(item.category, []);
    }
    groups.get(item.category).push(item);
  }
  return [...groups];
}
