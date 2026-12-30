import { useEffect, useState } from "react";

import { getJson } from "./api.js";

// Loads data when a page opens, and again when the path changes or the
// customer taps "Try again".
export function useApi(path) {
  const [result, setResult] = useState({ data: null, error: null });
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    // If the customer leaves before the reply arrives, ignore the reply.
    // Otherwise a slow Umhlanga menu could appear on the Pinetown page.
    let isCurrent = true;

    setResult({ data: null, error: null });
    getJson(path)
      .then((data) => isCurrent && setResult({ data, error: null }))
      .catch((error) => isCurrent && setResult({ data: null, error }));

    return () => {
      isCurrent = false;
    };
  }, [path, attempt]);

  return { ...result, retry: () => setAttempt((number) => number + 1) };
}
