import { useEffect, useState } from "react";

import { getJson } from "./api.js";

// Loads data when a page opens. If refreshMs is given, it loads again every so
// often, but only while the tab is visible. A hidden tab must not keep asking,
// because that uses up Thandi's data and keeps the database awake.
//
// isFinished(data) can say that nothing more will change, to stop refreshing.
export function useApi(path, { refreshMs = null, isFinished = null } = {}) {
  const [result, setResult] = useState({ path, data: null, error: null });
  const [refreshCount, setRefreshCount] = useState(0);

  useEffect(() => {
    let isCurrent = true; // Becomes false when the page closes or changes.
    let isLoading = false;
    let timer = null;

    async function load() {
      if (isLoading) return;
      isLoading = true;
      clearTimeout(timer);

      let keepRefreshing = refreshMs !== null;
      try {
        const data = await getJson(path);
        if (!isCurrent) return;
        setResult({ path, data, error: null });
        if (isFinished?.(data)) keepRefreshing = false;
      } catch (error) {
        if (!isCurrent) return;
        // Keep showing the last good data when the signal drops.
        setResult((old) => ({
          path,
          data: old.path === path ? old.data : null,
          error,
        }));
        if (isNotFound(error)) keepRefreshing = false;
      }

      isLoading = false;
      if (keepRefreshing && !document.hidden) {
        timer = setTimeout(load, refreshMs);
      }
    }

    function handleVisibilityChange() {
      clearTimeout(timer);
      if (!document.hidden) load(); // Back on screen, so catch up at once.
    }

    load();
    if (refreshMs !== null) {
      document.addEventListener("visibilitychange", handleVisibilityChange);
    }

    return () => {
      isCurrent = false;
      clearTimeout(timer);
      document.removeEventListener("visibilitychange", handleVisibilityChange);
    };
  }, [path, refreshMs, isFinished, refreshCount]);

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
