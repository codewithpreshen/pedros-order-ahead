// Prices are whole cents everywhere. They only become rand here, for showing.
export function formatRand(cents) {
  return `R${(cents / 100).toFixed(2)}`;
}

// Turns what Priya types, such as "79.90", "79,9" or "R80", into whole cents.
// Returns null if it isn't a price. It works on the text itself, because sums
// with decimals are not exact: 1.15 * 100 gives 114.99999999999999.
export function parseRand(text) {
  const match = /^R? ?(\d{1,6})(?:[.,](\d{1,2}))?$/i.exec(text.trim());
  if (!match) return null;
  const [, rand, cents = ""] = match;
  return Number(rand + cents.padEnd(2, "0"));
}
