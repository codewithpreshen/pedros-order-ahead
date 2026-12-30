import { getChoices } from "../options.js";

// How an item should be made, for the cart and the receipt.
export default function Choices({ options }) {
  if (!options) return null;
  return (
    <span className="hint choices">
      {getChoices(options).join(", ")}
      {options.note && <em>“{options.note}”</em>}
    </span>
  );
}
