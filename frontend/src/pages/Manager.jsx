import { ChartColumn, ChefHat, MapPin, UtensilsCrossed } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router";

import LoadingPage from "../components/LoadingPage.jsx";
import Notice from "../components/Notice.jsx";
import TopBar from "../components/TopBar.jsx";
import { useApi } from "../useApi.js";
import MenuEditor from "./manager/MenuEditor.jsx";
import SalesSummary from "./manager/SalesSummary.jsx";

export default function Manager({ slug }) {
  const managerPath = `/api/stores/${encodeURIComponent(slug)}/manager`;
  const { data: menu, error, refresh } = useApi(`${managerPath}/menu`);
  const [tab, setTab] = useState("menu");

  if (!menu) {
    return (
      <LoadingPage
        error={error}
        retry={refresh}
        notFoundText="We can't find that store"
      />
    );
  }

  return (
    <>
      <TopBar title={`Manager · ${menu.store.name}`} isWide>
        <Link className="bar-link" to="/manager">
          <MapPin aria-hidden="true" size={18} />
          Change store
        </Link>
      </TopBar>

      <div className="manager">
        {/* Down the side on a big screen, and across the top on a phone. */}
        <nav className="manager-nav" aria-label="Manager">
          <button aria-pressed={tab === "menu"} onClick={() => setTab("menu")}>
            <UtensilsCrossed aria-hidden="true" />
            Menu
          </button>
          <button
            aria-pressed={tab === "summary"}
            onClick={() => setTab("summary")}
          >
            <ChartColumn aria-hidden="true" />
            Sales
          </button>
          <Link to={`/${slug}/kitchen`}>
            <ChefHat aria-hidden="true" />
            Kitchen
          </Link>
        </nav>

        <main className="page">
          {error && (
            <Notice isProblem>
              No connection. This list may be out of date.
            </Notice>
          )}
          {tab === "menu" ? (
            <MenuEditor
              menu={menu}
              managerPath={managerPath}
              onSaved={refresh}
            />
          ) : (
            <SalesSummary managerPath={managerPath} />
          )}
        </main>
      </div>
    </>
  );
}
