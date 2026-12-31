import { WifiOff } from "lucide-react";

import logo from "../assets/logo.svg";
import LoadingPage from "../components/LoadingPage.jsx";
import { useApi } from "../useApi.js";

const REFRESH_MS = 5000;
// Nobody can scroll a TV, so only show as many as always fit.
const MOST_READY = 12;
const MOST_PREPARING = 10;

// For the TV at the counter. It has no buttons and only shows order numbers.
export default function Board({ slug }) {
  const { data: board, error, refresh } = useApi(
    `/api/stores/${encodeURIComponent(slug)}/board`,
    { refreshMs: REFRESH_MS },
  );

  if (!board) {
    return (
      <LoadingPage
        error={error}
        retry={refresh}
        notFoundText="We can't find that store"
      />
    );
  }

  return (
    <div className="board">
      <header className="board-top">
        <img src={logo} alt="" />
        <h1>Pedros {board.store.name}</h1>
        {error && (
          <p className="board-offline" role="alert">
            <WifiOff aria-hidden="true" />
            No connection. Please ask at the counter.
          </p>
        )}
      </header>
      <main className="board-columns">
        <Column
          className="board-ready"
          title="Ready to collect"
          codes={board.ready}
          most={MOST_READY}
          emptyText="Your number will show here"
        />
        <Column
          className="board-preparing"
          title="On the grill"
          codes={board.preparing}
          most={MOST_PREPARING}
          emptyText="Nothing on the grill"
        />
      </main>
    </div>
  );
}

function Column({ className, title, codes, most, emptyText }) {
  const hiddenCount = codes.length - most;
  return (
    <section className={className}>
      <h2>{title}</h2>
      {codes.length === 0 && <p>{emptyText}</p>}
      {/* The key makes each new number appear with its own little animation. */}
      <ul className="plain-list board-codes" aria-live="polite">
        {codes.slice(0, most).map((code) => (
          <li key={code}>{code}</li>
        ))}
      </ul>
      {hiddenCount > 0 && <p>and {hiddenCount} more</p>}
    </section>
  );
}
