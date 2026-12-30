import { Flame } from "lucide-react";

// The big red heading with a slanted edge, under the top bar.
export default function Hero({ tag, title, isBig = false, children }) {
  return (
    <div className={isBig ? "hero big" : "hero"}>
      <Flame className="hero-flame" aria-hidden="true" fill="currentColor" />
      <span className="tag">{tag}</span>
      <h1>{title}</h1>
      {children}
    </div>
  );
}
