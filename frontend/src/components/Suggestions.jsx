import { Plus } from "lucide-react";

import { formatRand } from "../money.js";
import { getAddOns } from "../options.js";
import ItemPicture from "./ItemPicture.jsx";

const MOST_SHOWN = 4;

// Offers sides and drinks that aren't in the cart yet.
export default function Suggestions({ menu, cart, lines }) {
  const has = (category) =>
    lines.some((line) => line.item.category === category);
  const notInCart = (item) => cart.quantityOf(item.id) === 0;
  const drinks = getAddOns(menu, "Drinks").filter(notInCart);
  const sides = getAddOns(menu, "Sides").filter(notInCart);

  // Offer what the meal is missing. If nothing is missing, offer some of both.
  let items = mix(drinks, sides);
  let title = "Goes well with your meal";
  if (!has("Drinks") && has("Sides")) {
    items = drinks;
    title = "Something to drink?";
  } else if (has("Drinks") && !has("Sides")) {
    items = sides;
    title = "Add a side?";
  } else if (!has("Drinks")) {
    title = "Make it a meal";
  }
  if (items.length === 0) return null;

  return (
    <section className="suggestions">
      <h3>{title}</h3>
      <ul className="plain-list">
        {items.slice(0, MOST_SHOWN).map((item) => (
          <li key={item.id}>
            <button
              aria-label={`Add ${item.name}, ${formatRand(item.price_cents)}`}
              onClick={() => cart.add(item.id)}
            >
              <ItemPicture url={item.image_url} category={item.category} />
              <span>
                {item.name}
                <strong>+{formatRand(item.price_cents)}</strong>
              </span>
              <Plus aria-hidden="true" size={20} strokeWidth={3} />
            </button>
          </li>
        ))}
      </ul>
    </section>
  );
}

// [a, b] and [1, 2] become [a, 1, b, 2].
function mix(first, second) {
  const longest = Math.max(first.length, second.length);
  return Array.from({ length: longest }, (_, index) => [
    first[index],
    second[index],
  ])
    .flat()
    .filter(Boolean);
}
