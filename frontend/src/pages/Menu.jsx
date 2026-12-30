import { Link } from "react-router";

import ItemPicture from "../components/ItemPicture.jsx";
import LastOrderLink from "../components/LastOrderLink.jsx";
import LoadingOrError from "../components/LoadingOrError.jsx";
import QuantityPicker from "../components/QuantityPicker.jsx";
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
      <main className="page">
        <LoadingOrError
          error={error}
          retry={refresh}
          notFoundText="We can't find that store"
        />
      </main>
    );
  }

  const lines = getCartLines(cart, menu);
  const itemCount = lines.reduce((count, line) => count + line.quantity, 0);

  return (
    <>
      <header className="top-bar">
        <h1>Pedros {menu.store.name}</h1>
        <Link to="/">Change store</Link>
      </header>

      <main className="page">
        <LastOrderLink />
        {groupByCategory(menu.items).map(([category, items]) => (
          <section key={category}>
            <h2>{category}</h2>
            <ul className="plain-list">
              {items.map((item) => (
                <MenuItem key={item.id} item={item} cart={cart} />
              ))}
            </ul>
          </section>
        ))}
      </main>

      {itemCount > 0 && (
        <div className="bottom-bar">
          <Link className="button wide" to={`/${slug}/cart`}>
            View cart ({itemCount}) · {formatRand(getTotalCents(lines))}
          </Link>
        </div>
      )}
    </>
  );
}

function MenuItem({ item, cart }) {
  return (
    <li className={item.sold_out ? "item-row sold-out" : "item-row"}>
      <ItemPicture url={item.image_url} />
      <div className="item-details">
        <h3>{item.name}</h3>
        {item.description && <p>{item.description}</p>}
        <strong>{formatRand(item.price_cents)}</strong>
      </div>
      {item.sold_out ? (
        <span className="sold-out-label">Sold out</span>
      ) : (
        <QuantityPicker
          name={item.name}
          quantity={cart.quantityOf(item.id)}
          onChange={(quantity) => cart.setQuantity(item.id, quantity)}
        />
      )}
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
