import LastOrderLink from "../components/LastOrderLink.jsx";
import StoreList from "../components/StoreList.jsx";

export default function StorePicker() {
  return (
    <main className="page">
      <h1>Pedros Order-Ahead</h1>
      <LastOrderLink />
      <p>Order now and collect when it's ready. Where will you collect?</p>
      <StoreList getPath={(slug) => `/${slug}`} />
    </main>
  );
}
