// "options" has the same shape here as on the server. See ItemOptions there.

// The choices as short words, in the order the kitchen needs them.
export function getChoices(options) {
  if (!options) return [];
  return [
    options.piece,
    options.flavour,
    options.extra_basting && "Extra basting",
    options.well_done && "Well done",
  ].filter(Boolean);
}

// Extra basting makes no sense on a dry sprinkle or on plain chicken.
export function hasBasting(flavour) {
  return isBasting(flavour) && flavour !== "No Basting";
}

export function isBasting(flavour) {
  return flavour.endsWith("Basting");
}

// The sides and drinks that can be bought right now.
export function getAddOns(menu, category) {
  return menu.items.filter(
    (item) => item.category === category && !item.sold_out,
  );
}
