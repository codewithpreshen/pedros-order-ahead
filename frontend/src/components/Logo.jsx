import logo from "../assets/logo.svg";

export default function Logo() {
  return (
    <span className="logo">
      <img className="logo-badge" src={logo} alt="" />
      <span className="logo-name">
        Pedros
        <small>Order ahead</small>
      </span>
    </span>
  );
}
