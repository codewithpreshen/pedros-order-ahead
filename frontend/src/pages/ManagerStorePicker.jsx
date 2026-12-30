import StoreList from "../components/StoreList.jsx";

export default function ManagerStorePicker() {
  return (
    <main className="page">
      <h1>Pedros Manager</h1>
      <p>Which store do you want to manage?</p>
      <StoreList getPath={(slug) => `/${slug}/manager`} />
    </main>
  );
}
