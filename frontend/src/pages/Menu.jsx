import { Link, useParams } from "react-router";

import LoadingOrError from "../components/LoadingOrError.jsx";
import { formatRand } from "../money.js";
import { useApi } from "../useApi.js";

export default function Menu() {
  const { slug } = useParams();
  const { data: menu, error, retry } = useApi(
    `/api/stores/${encodeURIComponent(slug)}/menu`,
  );

  // 404 is an unknown store and 422 is a badly formed name. Trying again
  // can't fix either one.
  if (error?.status === 404 || error?.status === 422) {
    return (
      <main className="page">
        <h1>We can't find that store</h1>
        <Link className="button" to="/">
          Choose a store
        </Link>
      </main>
    );
  }

  if (!menu) {
    return (
      <main className="page">
        <LoadingOrError error={error} retry={retry} />
      </main>
    );
  }

  return (
    <>
      <header className="top-bar">
        <h1>Pedros {menu.store.name}</h1>
        <Link to="/">Change store</Link>
      </header>
      <main className="page">
        {groupByCategory(menu.items).map(([category, items]) => (
          <section key={category}>
            <h2>{category}</h2>
            <ul className="menu-list">
              {items.map((item) => (
                <MenuItem key={item.id} item={item} />
              ))}
            </ul>
          </section>
        ))}
      </main>
    </>
  );
}

function MenuItem({ item }) {
  return (
    <li className={item.sold_out ? "menu-item sold-out" : "menu-item"}>
      <div>
        <h3>{item.name}</h3>
        {item.description && <p>{item.description}</p>}
      </div>
      <div className="menu-item-price">
        <strong>{formatRand(item.price_cents)}</strong>
        {item.sold_out && <span className="sold-out-label">Sold out</span>}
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
