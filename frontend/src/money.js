// Prices are whole cents everywhere. They only become rand here, for showing.
export function formatRand(cents) {
  return `R${(cents / 100).toFixed(2)}`;
}
