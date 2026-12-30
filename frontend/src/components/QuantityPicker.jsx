import { MAX_QUANTITY } from "../useCart.js";

// An "Add" button that turns into - 1 + once the item is in the cart.
export default function QuantityPicker({ name, quantity, onChange }) {
  if (quantity === 0) {
    return (
      <button
        className="button small"
        aria-label={`Add ${name}`}
        onClick={() => onChange(1)}
      >
        Add
      </button>
    );
  }
  return (
    <div className="quantity-picker">
      <button
        aria-label={`One less ${name}`}
        onClick={() => onChange(quantity - 1)}
      >
        −
      </button>
      <span aria-live="polite">{quantity}</span>
      <button
        aria-label={`One more ${name}`}
        disabled={quantity >= MAX_QUANTITY}
        onClick={() => onChange(quantity + 1)}
      >
        +
      </button>
    </div>
  );
}
