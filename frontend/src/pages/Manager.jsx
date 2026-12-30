import { useState } from "react";
import { Link } from "react-router";

import LoadingOrError from "../components/LoadingOrError.jsx";
import { useApi } from "../useApi.js";
import MenuEditor from "./manager/MenuEditor.jsx";
import SalesSummary from "./manager/SalesSummary.jsx";

export default function Manager({ slug }) {
  const managerPath = `/api/stores/${encodeURIComponent(slug)}/manager`;
  const { data: menu, error, refresh } = useApi(`${managerPath}/menu`);
  const [tab, setTab] = useState("menu");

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

  return (
    <>
      <header className="top-bar">
        <h1>Manager · {menu.store.name}</h1>
        <Link to="/manager">Change store</Link>
      </header>
      <main className="page">
        <div className="tabs">
          <button aria-pressed={tab === "menu"} onClick={() => setTab("menu")}>
            Menu
          </button>
          <button
            aria-pressed={tab === "summary"}
            onClick={() => setTab("summary")}
          >
            Sales summary
          </button>
        </div>

        {error && (
          <p className="problem" role="alert">
            No connection. This list may be out of date.
          </p>
        )}
        {tab === "menu" ? (
          <MenuEditor menu={menu} managerPath={managerPath} onSaved={refresh} />
        ) : (
          <SalesSummary managerPath={managerPath} />
        )}
      </main>
    </>
  );
}
