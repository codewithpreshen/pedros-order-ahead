import Logo from "./Logo.jsx";

// The red bar at the top of every page. "children" goes on the right. isWide
// is for the staff screens, which use the full width of the window.
export default function TopBar({ title, isWide = false, children }) {
  return (
    <header className={isWide ? "top-bar wide" : "top-bar"}>
      <Logo />
      {title && <h1>{title}</h1>}
      {children}
    </header>
  );
}
