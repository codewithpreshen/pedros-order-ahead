import { Link } from "react-router";

import { isNotFound } from "../useApi.js";

// Shown in place of a page's content until its data arrives.
export default function LoadingOrError({ error, retry, notFoundText }) {
  if (!error) {
    return <p role="status">Loading…</p>;
  }
  if (isNotFound(error)) {
    return (
      <>
        <h1>{notFoundText}</h1>
        <Link className="button" to="/">
          Choose a store
        </Link>
      </>
    );
  }
  return (
    <div role="alert">
      <p>{error.message}</p>
      <button className="button" onClick={retry}>
        Try again
      </button>
    </div>
  );
}
