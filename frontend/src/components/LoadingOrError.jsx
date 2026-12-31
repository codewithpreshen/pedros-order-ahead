import { CircleAlert, SearchX } from "lucide-react";
import { Link } from "react-router";

import logo from "../assets/logo.svg";
import { isNotFound } from "../useApi.js";

// Shown in place of a page's content until its data arrives.
export default function LoadingOrError({ error, retry, notFoundText }) {
  if (!error) {
    return (
      <div className="message" role="status">
        <span className="message-icon loading">
          <img src={logo} alt="" />
        </span>
        <p>Loading…</p>
      </div>
    );
  }
  if (isNotFound(error)) {
    return (
      <div className="message">
        <span className="message-icon">
          <SearchX aria-hidden="true" size={40} />
        </span>
        <h1>{notFoundText}</h1>
        <Link className="button" to="/">
          Choose a store
        </Link>
      </div>
    );
  }
  return (
    <div className="message" role="alert">
      <span className="message-icon">
        <CircleAlert aria-hidden="true" size={40} />
      </span>
      <p>{error.message}</p>
      <button className="button" onClick={retry}>
        Try again
      </button>
    </div>
  );
}
