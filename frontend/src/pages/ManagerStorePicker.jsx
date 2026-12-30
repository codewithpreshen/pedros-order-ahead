import Hero from "../components/Hero.jsx";
import StoreList from "../components/StoreList.jsx";
import TileStrip from "../components/TileStrip.jsx";
import TopBar from "../components/TopBar.jsx";

export default function ManagerStorePicker() {
  return (
    <>
      <TopBar />
      <Hero tag="Manager" title="Choose your store">
        <p>Update the menu, mark items sold out and see your sales.</p>
      </Hero>
      <main className="page">
        <StoreList getPath={(slug) => `/${slug}/manager`} />
      </main>
      <TileStrip />
    </>
  );
}
