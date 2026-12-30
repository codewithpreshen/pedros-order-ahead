import { Link } from "react-router";

import { useApi } from "../useApi.js";
import LoadingOrError from "./LoadingOrError.jsx";

// A big button for each store. getPath(slug) says which page it opens.
export default function StoreList({ getPath }) {
  const { data: stores, error, refresh } = useApi("/api/stores");

  if (!stores) return <LoadingOrError error={error} retry={refresh} />;

  return (
    <nav className="store-list" aria-label="Stores">
      {stores.map((store) => (
        <Link key={store.slug} className="button" to={getPath(store.slug)}>
          {store.name}
        </Link>
      ))}
    </nav>
  );
}
