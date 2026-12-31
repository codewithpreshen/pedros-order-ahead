import logo from "../assets/logo.svg";

// The big red heading with a slanted edge, under the top bar.
export default function Hero({ tag, title, isBig = false, children }) {
  return (
    <div className={isBig ? "hero big" : "hero"}>
      <img className="hero-logo" src={logo} alt="" />
      <span className="tag">{tag}</span>
      <h1>{title}</h1>
      {children}
    </div>
  );
}
