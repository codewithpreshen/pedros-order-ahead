import { useRef, useState } from "react";

import { load, save } from "./storage.js";

export const MAX_QUANTITY = 20; // Of each item. The server enforces this too.

// Each store has its own cart, because each has its own sold-out list.
//
// A cart is a list of lines. A hot half chicken and a mild one are the same
// item but need two lines. "options" is null for items without choices.
//
// checkoutKey is the random key that stops double orders. It belongs to the
// cart and is only replaced once the server confirms an order. Every tap and
// retry sends the same key, so the server knows that they are the same order.
export function useCart(slug) {
  const storageName = `cart-lines-${slug}`;
  const [cart, setCart] = useState(() => load(storageName) ?? newCart());

  // React only updates "cart" when it next redraws the page. Two quick taps
  // could both start from the old cart and lose one, so changes start from here.
  const latestCart = useRef(cart);

  function change(updated) {
    latestCart.current = updated;
    setCart(updated);
    save(storageName, updated);
  }

  // Adding something that is already in the cart makes that line bigger.
  function add(itemId, quantity = 1, options = null) {
    const lines = latestCart.current.lines;
    const key = JSON.stringify([itemId, options]);
    const old = lines.find((line) => line.key === key);
    const allowed = Math.min(quantity, MAX_QUANTITY - countItem(lines, itemId));
    if (allowed < 1) return;
    change({
      ...latestCart.current,
      lines: old
        ? lines.map((line) =>
            line === old ? { ...old, quantity: old.quantity + allowed } : line,
          )
        : [...lines, { key, itemId, options, quantity: allowed }],
    });
  }

  function setQuantity(key, quantity) {
    change({
      ...latestCart.current,
      lines: latestCart.current.lines
        .map((line) => (line.key === key ? { ...line, quantity } : line))
        .filter((line) => line.quantity > 0),
    });
  }

  return {
    checkoutKey: cart.checkoutKey,
    lines: cart.lines,
    quantityOf: (itemId) => countItem(cart.lines, itemId),
    add,
    setQuantity,
    clear: () => change(newCart()),
    keepItemsForNewOrder: () =>
      change({ ...newCart(), lines: latestCart.current.lines }),
  };
}

function newCart() {
  return { checkoutKey: crypto.randomUUID(), lines: [] };
}

function countItem(lines, itemId) {
  return lines
    .filter((line) => line.itemId === itemId)
    .reduce((count, line) => count + line.quantity, 0);
}

// The cart only holds ids, quantities and choices. Names and prices always
// come from the menu we just loaded, so an old price can't get stuck in it.
export function getCartLines(cart, menu) {
  return cart.lines
    .map((line) => ({
      ...line,
      item: menu.items.find((item) => item.id === line.itemId),
    }))
    .filter((line) => line.item);
}

// Only for showing. The server works out the real total from its own prices.
export function getTotalCents(lines) {
  return lines.reduce(
    (total, line) => total + line.item.price_cents * line.quantity,
    0,
  );
}
