import { RefreshCw } from "lucide-react";
import { useState } from "react";

import LoadingOrError from "../../components/LoadingOrError.jsx";
import Notice from "../../components/Notice.jsx";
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
      <div className="page-title">
        <h2>Sales</h2>
        <button className="button plain" onClick={refresh}>
          <RefreshCw aria-hidden="true" size={18} />
          Refresh
        </button>
      </div>
      <div className="card date-range">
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

      {summary && error && (
        <Notice isProblem>
          No connection. These figures may be out of date.
        </Notice>
      )}
      {summary && <SummaryDetails summary={summary} />}
      {!summary && error?.status === 422 && (
        <Notice isProblem>
          {dates.from && dates.to && dates.from > dates.to
            ? "The From date must be on or before the To date."
            : "Please choose both dates, from 2020 onwards."}
        </Notice>
      )}
      {!summary && error?.status !== 422 && (
        <LoadingOrError
          error={error}
          retry={refresh}
          notFoundText="We can't find that store"
        />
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
  // The first item sold the most, so every bar is compared with it.
  const mostSold = summary.top_items[0]?.quantity;

  return (
    <>
      <div className="figures">
        <Figure
          title="Sales"
          value={formatRand(summary.sales_cents)}
          note={`${countOrders(summary.collected_count)} collected`}
          isMain
        />
        <Figure
          title="Still open"
          value={formatRand(summary.open_cents)}
          note={countOrders(summary.open_count)}
        />
        <Figure
          title="Not collected"
          value={formatRand(summary.not_collected_cents)}
          note={countOrders(summary.not_collected_count)}
        />
      </div>
      <p className="hint">
        Sales only counts collected orders, because customers pay at the
        counter.
        {summary.cancelled_count > 0 &&
          ` Customers also cancelled ${countOrders(summary.cancelled_count)}.`}
      </p>

      <section className="card">
        <h3 className="category-title">Top items</h3>
        {summary.top_items.length === 0 ? (
          <p>No collected orders.</p>
        ) : (
          <ol className="plain-list top-items">
            {summary.top_items.map((item) => (
              <li key={item.item_name}>
                <span>{item.item_name}</span>
                <strong>{item.quantity} sold</strong>
                <span className="bar" aria-hidden="true">
                  <span
                    style={{ width: `${(item.quantity / mostSold) * 100}%` }}
                  />
                </span>
              </li>
            ))}
          </ol>
        )}
      </section>
    </>
  );
}

function Figure({ title, value, note, isMain = false }) {
  return (
    <div className={isMain ? "card figure main-figure" : "card figure"}>
      <span>{title}</span>
      <strong>{value}</strong>
      <span>{note}</span>
    </div>
  );
}

function countOrders(count) {
  return count === 1 ? "1 order" : `${count} orders`;
}
