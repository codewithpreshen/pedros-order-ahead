import { useRef, useState } from "react";

import { load, save } from "./storage.js";

export const MAX_QUANTITY = 20; // The server enforces this too.

// Each store has its own cart, because each has its own sold-out list.
//
// checkoutKey is the random key that stops double orders. It belongs to the
// cart and is only replaced once the server confirms an order. Every tap and
// retry sends the same key, so the server knows that they are the same order.
export function useCart(slug) {
  const storageName = `cart-${slug}`;
  const [cart, setCart] = useState(() => load(storageName) ?? newCart());

  // React only updates "cart" when it next redraws the page. Two quick taps
  // could both start from the old cart and lose one, so changes start from here.
  const latestCart = useRef(cart);

  function change(updated) {
    latestCart.current = updated;
    setCart(updated);
    save(storageName, updated);
  }

  function setQuantity(itemId, quantity) {
    const quantities = { ...latestCart.current.quantities, [itemId]: quantity };
    if (quantity < 1) delete quantities[itemId];
    change({ ...latestCart.current, quantities });
  }

  return {
    checkoutKey: cart.checkoutKey,
    quantityOf: (itemId) => cart.quantities[itemId] ?? 0,
    setQuantity,
    clear: () => change(newCart()),
    keepItemsForNewOrder: () =>
      change({ ...newCart(), quantities: latestCart.current.quantities }),
  };
}

function newCart() {
  return { checkoutKey: crypto.randomUUID(), quantities: {} };
}

// The cart only holds ids and quantities. Names and prices always come from
// the menu we just loaded, so an old price can't get stuck in the cart.
export function getCartLines(cart, menu) {
  return menu.items
    .map((item) => ({ item, quantity: cart.quantityOf(item.id) }))
    .filter((line) => line.quantity > 0);
}

// Only for showing. The server works out the real total from its own prices.
export function getTotalCents(lines) {
  return lines.reduce(
    (total, line) => total + line.item.price_cents * line.quantity,
    0,
  );
}
