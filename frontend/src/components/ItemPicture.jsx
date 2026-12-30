import { CupSoda, Drumstick, Hamburger, Salad, Utensils } from "lucide-react";

const CATEGORY_ICONS = {
  Chicken: Drumstick,
  Burgers: Hamburger,
  Sides: Salad,
  Drinks: CupSoda,
};

// The item's picture, or a drawing of its category if it has none. The alt
// text is empty because the item's name is always right next to it.
export default function ItemPicture({ url, category }) {
  if (url) {
    return <img className="item-picture" src={url} alt="" loading="lazy" />;
  }
  const Icon = CATEGORY_ICONS[category] ?? Utensils;
  return (
    <span className="item-picture">
      <Icon aria-hidden="true" size="50%" strokeWidth={1.75} />
    </span>
  );
}
