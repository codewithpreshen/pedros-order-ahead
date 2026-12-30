// The server sends whole cents. This is only for showing them, never for sums.
export function formatRand(cents) {
  return `R${(cents / 100).toFixed(2)}`;
}
