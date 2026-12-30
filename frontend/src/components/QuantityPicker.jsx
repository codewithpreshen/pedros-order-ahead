import { Minus, Plus } from "lucide-react";

import { MAX_QUANTITY } from "../useCart.js";

// An "Add" button that turns into - 1 + once the item is in the cart.
export default function QuantityPicker({
  name,
  quantity,
  onChange,
  min = 0,
  max = MAX_QUANTITY,
}) {
  if (quantity === 0) {
    return (
      <button
        className="button small"
        aria-label={`Add ${name}`}
        onClick={() => onChange(1)}
      >
        <Plus aria-hidden="true" size={18} strokeWidth={3} />
        Add
      </button>
    );
  }
  return (
    <div className="quantity-picker">
      <button
        type="button"
        aria-label={`One less ${name}`}
        disabled={quantity <= min}
        onClick={() => onChange(quantity - 1)}
      >
        <Minus aria-hidden="true" size={18} strokeWidth={3} />
      </button>
      <span aria-live="polite">{quantity}</span>
      <button
        type="button"
        aria-label={`One more ${name}`}
        disabled={quantity >= max}
        onClick={() => onChange(quantity + 1)}
      >
        <Plus aria-hidden="true" size={18} strokeWidth={3} />
      </button>
    </div>
  );
}
