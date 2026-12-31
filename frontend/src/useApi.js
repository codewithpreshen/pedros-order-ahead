import { useEffect, useState } from "react";

import { getJson } from "./api.js";
import { load as loadCopy, save as saveCopy } from "./storage.js";

const RETRY_MS = 10000;

// Loads data when a page opens. If refreshMs is given, it loads again every so
// often, but only while the tab is visible. A hidden tab must not keep asking,
// because that uses up Thandi's data and keeps the database awake.
//
// isFinished(data) can say that nothing more will change, to stop refreshing.
//
// keepCopy saves the data on the phone. If the server can't be reached, the
// page gets that copy AND the error, so it must say that it may be old. The
// staff screens don't use this, because an old order list looks like a real one.
export function useApi(
  path,
  { refreshMs = null, isFinished = null, keepCopy = false } = {},
) {
  const [result, setResult] = useState({ path, data: null, error: null });
  const [refreshCount, setRefreshCount] = useState(0);

  useEffect(() => {
    let isCurrent = true; // Becomes false when the page closes or changes.
    let isLoading = false;
    let timer = null;
    let nextLoadMs = refreshMs; // Null means don't load again.

    async function load() {
      if (isLoading) return;
      isLoading = true;
      clearTimeout(timer);

      try {
        const data = await getJson(path);
        if (!isCurrent) return;
        setResult({ path, data, error: null });
        if (keepCopy) saveCopy(`copy:${path}`, data);
        nextLoadMs = isFinished?.(data) ? null : refreshMs;
      } catch (error) {
        if (!isCurrent) return;
        // Keep showing the last good data when the signal drops.
        const isGone = isNotFound(error);
        const copy = keepCopy && !isGone ? loadCopy(`copy:${path}`) : null;
        setResult((old) => ({
          path,
          data: (old.path === path ? old.data : null) ?? copy,
          error,
        }));
        nextLoadMs = isGone ? null : (refreshMs ?? (keepCopy ? RETRY_MS : null));
      }

      isLoading = false;
      if (nextLoadMs !== null && !document.hidden) {
        timer = setTimeout(load, nextLoadMs);
      }
    }

    function handleVisibilityChange() {
      clearTimeout(timer);
      // Back on screen, so catch up at once.
      if (!document.hidden && nextLoadMs !== null) load();
    }

    load();
    document.addEventListener("visibilitychange", handleVisibilityChange);

    return () => {
      isCurrent = false;
      clearTimeout(timer);
      document.removeEventListener("visibilitychange", handleVisibilityChange);
    };
  }, [path, refreshMs, isFinished, keepCopy, refreshCount]);

  function refresh() {
    setResult((old) => ({ ...old, error: null }));
    setRefreshCount((count) => count + 1);
  }

  // Never show one store's data under another store's address.
  const isForThisPath = result.path === path;
  return {
    data: isForThisPath ? result.data : null,
    error: isForThisPath ? result.error : null,
    refresh,
  };
}

// 404 is something that doesn't exist and 422 is a badly formed address.
// Trying again can't fix either one.
export function isNotFound(error) {
  return error?.status === 404 || error?.status === 422;
}
