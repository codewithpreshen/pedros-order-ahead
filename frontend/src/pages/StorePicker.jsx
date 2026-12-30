import { Link } from "react-router";

import LoadingOrError from "../components/LoadingOrError.jsx";
import { useApi } from "../useApi.js";

export default function StorePicker() {
  const { data: stores, error, retry } = useApi("/api/stores");

  return (
    <main className="page">
      <h1>Pedros Order-Ahead</h1>
      <p>Order now and collect when it's ready. Where will you collect?</p>

      {stores ? (
        <nav className="store-list" aria-label="Stores">
          {stores.map((store) => (
            <Link key={store.slug} className="button" to={`/${store.slug}`}>
              {store.name}
            </Link>
          ))}
        </nav>
      ) : (
        <LoadingOrError error={error} retry={retry} />
      )}
    </main>
  );
}
