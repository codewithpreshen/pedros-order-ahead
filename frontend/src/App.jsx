import { Link, Route, Routes } from "react-router";

import Menu from "./pages/Menu.jsx";
import StorePicker from "./pages/StorePicker.jsx";

// Decides which page to show for each address, like MapControllerRoute.
export default function App() {
  return (
    <Routes>
      <Route path="/" element={<StorePicker />} />
      <Route path="/:slug" element={<Menu />} />
      <Route path="*" element={<PageNotFound />} />
    </Routes>
  );
}

function PageNotFound() {
  return (
    <main className="page">
      <h1>Page not found</h1>
      <Link className="button" to="/">
        Choose a store
      </Link>
    </main>
  );
}
