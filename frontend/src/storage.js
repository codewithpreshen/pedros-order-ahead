// Saves small things on the phone, so they survive a refresh or closed tab.
// Everything is forgotten after a few hours, because yesterday's cart is old.

const KEEP_FOR_MS = 4 * 60 * 60 * 1000;

export function load(name) {
  try {
    const saved = JSON.parse(localStorage.getItem(name));
    const age = Date.now() - saved.savedAt;
    return age < KEEP_FOR_MS ? saved.value : null;
  } catch {
    return null; // Nothing saved, damaged, or the browser blocks storage.
  }
}

export function forget(name) {
  try {
    localStorage.removeItem(name);
  } catch {
    // The browser blocks storage, so nothing was saved anyway.
  }
}

export function save(name, value) {
  try {
    localStorage.setItem(name, JSON.stringify({ savedAt: Date.now(), value }));
  } catch {
    // Storage is full or blocked. The app still works until a refresh.
  }
}
