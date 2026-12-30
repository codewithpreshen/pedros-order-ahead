import { useState } from "react";

import LoadingOrError from "../../components/LoadingOrError.jsx";
import { formatRand } from "../../money.js";
import { useApi } from "../../useApi.js";

export default function DaySummary({ managerPath }) {
  // Empty means today. The server decides which day that is, because the
  // clock on Priya's device could be wrong.
  const [chosenDate, setChosenDate] = useState("");
  const { data: summary, error, refresh } = useApi(
    `${managerPath}/summary${chosenDate && `?date=${chosenDate}`}`,
  );

  return (
    <>
      <label className="field">
        Day
        <input
          type="date"
          min="2020-01-01"
          max="2100-01-01"
          value={chosenDate || summary?.date || ""}
          onChange={(event) => setChosenDate(event.target.value)}
        />
      </label>
      {summary && <SummaryDetails summary={summary} />}
      {!summary && error?.status === 422 && (
        <p className="problem">Please choose a date from 2020 onwards.</p>
      )}
      {!summary && error?.status !== 422 && (
        <LoadingOrError
          error={error}
          retry={refresh}
          notFoundText="We can't find that store"
        />
      )}
      {summary && (
        <button className="button" onClick={refresh}>
          Refresh
        </button>
      )}
    </>
  );
}

function SummaryDetails({ summary }) {
  return (
    <>
      <div className="figures">
        <Figure
          title="Sales"
          value={formatRand(summary.sales_cents)}
          note={`${countOrders(summary.collected_count)} collected`}
        />
        <Figure
          title="Not collected"
          value={formatRand(summary.uncollected_cents)}
          note={countOrders(summary.uncollected_count)}
        />
      </div>
      <p className="hint">
        Sales only counts collected orders, because customers pay at the
        counter.
      </p>

      <h2>Top items</h2>
      {summary.top_items.length === 0 ? (
        <p>Nothing collected yet.</p>
      ) : (
        <ol className="top-items">
          {summary.top_items.map((item) => (
            <li key={item.item_name}>
              {item.item_name} <strong>× {item.quantity}</strong>
            </li>
          ))}
        </ol>
      )}
    </>
  );
}

function Figure({ title, value, note }) {
  return (
    <div className="figure">
      <span>{title}</span>
      <strong>{value}</strong>
      <span>{note}</span>
    </div>
  );
}

function countOrders(count) {
  return count === 1 ? "1 order" : `${count} orders`;
}
