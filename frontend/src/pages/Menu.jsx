import { ArrowRight, MapPin, ShoppingBag } from "lucide-react";
import { Link } from "react-router";

import Hero from "../components/Hero.jsx";
import ItemPicture from "../components/ItemPicture.jsx";
import LastOrderLink from "../components/LastOrderLink.jsx";
import LoadingPage from "../components/LoadingPage.jsx";
import QuantityPicker from "../components/QuantityPicker.jsx";
import TileStrip from "../components/TileStrip.jsx";
import TopBar from "../components/TopBar.jsx";
import { formatRand } from "../money.js";
import { useApi } from "../useApi.js";
import { getCartLines, getTotalCents, useCart } from "../useCart.js";

export default function Menu({ slug }) {
  const cart = useCart(slug);
  const { data: menu, error, refresh } = useApi(
    `/api/stores/${encodeURIComponent(slug)}/menu`,
  );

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
        <LastOrderLink />
        {groups.map(([category, items]) => (
          <section key={category} id={category} className="menu-section">
            <h2>{category}</h2>
            <ul className="plain-list menu-grid">
              {items.map((item) => (
                <MenuItem key={item.id} item={item} cart={cart} />
              ))}
            </ul>
          </section>
        ))}
      </main>
      <TileStrip />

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

function MenuItem({ item, cart }) {
  return (
    <li className={item.sold_out ? "card menu-card sold-out" : "card menu-card"}>
      <ItemPicture url={item.image_url} category={item.category} />
      <div className="menu-card-text">
        <h3>{item.name}</h3>
        {item.description && <p className="hint">{item.description}</p>}
      </div>
      <div className="menu-card-buy">
        <span className="price">{formatRand(item.price_cents)}</span>
        {item.sold_out ? (
          <span className="sold-out-label">Sold out</span>
        ) : (
          <QuantityPicker
            name={item.name}
            quantity={cart.quantityOf(item.id)}
            onChange={(quantity) => cart.setQuantity(item.id, quantity)}
          />
        )}
      </div>
    </li>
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
