import { Flame } from "lucide-react";

// Our own mark. The real Pedros logo is theirs, so it isn't copied here.
export default function Logo() {
  return (
    <span className="logo">
      <span className="logo-badge">
        <Flame aria-hidden="true" strokeWidth={2.5} />
      </span>
      <span className="logo-name">
        Pedros
        <small>Order ahead</small>
      </span>
    </span>
  );
}
