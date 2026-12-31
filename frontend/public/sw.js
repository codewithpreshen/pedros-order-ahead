// A service worker: a small script the browser keeps and runs between the app
// and the network. It saves the app's own files, so the pages still open when
// the signal drops. Menus and orders are not saved here. See useApi.js.
//
// The network always goes first for a page, so a new version of the app shows
// up at once. The saved copy is only used when the network fails.

const CACHE = "pedros-app";

self.addEventListener("install", (event) => {
  self.skipWaiting();
  event.waitUntil(saveApp());
});

self.addEventListener("activate", (event) => {
  event.waitUntil(self.clients.claim());
});

self.addEventListener("fetch", (event) => {
  const { request } = event;
  const url = new URL(request.url);
  if (request.method !== "GET" || url.origin !== self.location.origin) return;

  if (request.mode === "navigate") {
    event.respondWith(openPage(event));
  } else if (url.pathname.startsWith("/assets/")) {
    // Their names change when they do, so a saved one is never out of date.
    event.respondWith(getAsset(url.pathname));
  }
});

async function openPage(event) {
  try {
    const page = await fetch(event.request);
    if (page.status >= 500) throw new Error("The server has a problem.");
    event.waitUntil(saveApp().catch(() => {})); // Try again at the next page.
    return page;
  } catch {
    // Every address uses the same page. React then picks what to show.
    return (await caches.match("/")) ?? Response.error();
  }
}

async function getAsset(path) {
  return (await caches.match(path)) ?? fetch(path);
}

// Saves the newest page and every file it needs, and removes old ones. The
// page is saved last, so a half-finished download is never used.
async function saveApp() {
  const page = await fetch("/", { cache: "no-cache" });
  if (!page.ok) return;
  const html = await page.clone().text();

  const cache = await caches.open(CACHE);
  const savedPage = await cache.match("/");
  if (savedPage && (await savedPage.text()) === html) return;

  const needed = new Set();
  async function saveFilesNamedIn(text) {
    for (const [path] of text.matchAll(/\/assets\/[\w.-]+/g)) {
      if (needed.has(path)) continue;
      needed.add(path);
      const file = await getAsset(path);
      if (!file.ok) throw new Error(`Could not save ${path}`);
      await cache.put(path, file.clone());
      // These name more files, such as the fonts.
      if (/\.(css|js)$/.test(path)) await saveFilesNamedIn(await file.text());
    }
  }
  await saveFilesNamedIn(html);
  await cache.put("/", page);

  for (const { url } of await cache.keys()) {
    const path = new URL(url).pathname;
    if (path !== "/" && !needed.has(path)) await cache.delete(path);
  }
}
