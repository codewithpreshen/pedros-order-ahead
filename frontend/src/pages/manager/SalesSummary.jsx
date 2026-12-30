import { useState } from "react";

import LoadingOrError from "../../components/LoadingOrError.jsx";
import { formatRand } from "../../money.js";
import { useApi } from "../../useApi.js";

export default function SalesSummary({ managerPath }) {
  // Null means today. The server decides which day that is, because the clock
  // on Priya's device could be wrong.
  const [chosenDates, setChosenDates] = useState(null);
  const query = chosenDates
    ? `?from_date=${chosenDates.from}&to_date=${chosenDates.to}`
    : "";
  const { data: summary, error, refresh } = useApi(
    `${managerPath}/summary${query}`,
  );

  const dates = chosenDates ?? {
    from: summary?.from_date ?? "",
    to: summary?.to_date ?? "",
  };

  return (
    <>
      <div className="date-range">
        <DateField
          label="From"
          value={dates.from}
          onChange={(from) => setChosenDates({ ...dates, from })}
        />
        <DateField
          label="To"
          value={dates.to}
          onChange={(to) => setChosenDates({ ...dates, to })}
        />
      </div>

      {summary && <SummaryDetails summary={summary} />}
      {!summary && error?.status === 422 && (
        <p className="problem" role="alert">
          {dates.from && dates.to && dates.from > dates.to
            ? "The From date must be on or before the To date."
            : "Please choose both dates, from 2020 onwards."}
        </p>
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

function DateField({ label, value, onChange }) {
  return (
    <label className="field">
      {label}
      <input
        type="date"
        min="2020-01-01"
        max="2100-01-01"
        value={value}
        onChange={(event) => onChange(event.target.value)}
      />
    </label>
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
        <p>No collected orders.</p>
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
