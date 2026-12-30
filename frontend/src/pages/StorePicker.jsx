import { Drumstick, Flame, ShoppingBag } from "lucide-react";

import Hero from "../components/Hero.jsx";
import LastOrderLink from "../components/LastOrderLink.jsx";
import StoreList from "../components/StoreList.jsx";
import TileStrip from "../components/TileStrip.jsx";
import TopBar from "../components/TopBar.jsx";

const STEPS = [
  { Icon: Drumstick, title: "Order", text: "Pick your meal on your phone." },
  { Icon: Flame, title: "We grill", text: "Watch your order's progress live." },
  { Icon: ShoppingBag, title: "Collect", text: "Pay at the counter and enjoy." },
];

export default function StorePicker() {
  return (
    <>
      <TopBar />
      <Hero isBig tag="Flame-grilled" title="Skip the lunch queue">
        <p>
          Order flame-grilled chicken now, and collect it when it's ready. No
          app and no account needed.
        </p>
      </Hero>
      <main className="page">
        <LastOrderLink />
        <h2>Where will you collect?</h2>
        <StoreList getPath={(slug) => `/${slug}`} />

        <h2>How it works</h2>
        <ol className="plain-list how-it-works">
          {STEPS.map(({ Icon, title, text }) => (
            <li key={title}>
              <span className="how-icon">
                <Icon aria-hidden="true" />
              </span>
              <div>
                <h3>{title}</h3>
                <p className="hint">{text}</p>
              </div>
            </li>
          ))}
        </ol>
      </main>
      <TileStrip />
    </>
  );
}
