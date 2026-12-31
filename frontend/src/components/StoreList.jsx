import { ArrowRight, MapPin } from "lucide-react";
import { Link } from "react-router";

import { useApi } from "../useApi.js";
import LoadingOrError from "./LoadingOrError.jsx";

// A big card for each store. getPath(slug) says which page it opens.
export default function StoreList({ getPath }) {
  const { data: stores, error, refresh } = useApi("/api/stores", {
    keepCopy: true,
  });

  if (!stores) return <LoadingOrError error={error} retry={refresh} />;

  return (
    <nav className="store-list" aria-label="Stores">
      {stores.map((store) => (
        <Link
          key={store.slug}
          className="card store-card"
          to={getPath(store.slug)}
        >
          <span className="store-pin">
            <MapPin aria-hidden="true" />
          </span>
          <span>
            {store.name}
            {store.address && (
              <span className="store-address">{store.address}</span>
            )}
          </span>
          <ArrowRight aria-hidden="true" className="store-arrow" />
        </Link>
      ))}
    </nav>
  );
}
