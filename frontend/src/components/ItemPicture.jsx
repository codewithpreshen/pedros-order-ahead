// The alt text is empty because the item's name is always right next to it.
export default function ItemPicture({ url }) {
  if (!url) return null;
  return <img className="item-picture" src={url} alt="" loading="lazy" />;
}
