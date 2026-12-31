import { Route, Routes, useParams } from "react-router";

import LoadingPage from "./components/LoadingPage.jsx";
import Board from "./pages/Board.jsx";
import Checkout from "./pages/Checkout.jsx";
import Kitchen from "./pages/Kitchen.jsx";
import Manager from "./pages/Manager.jsx";
import ManagerStorePicker from "./pages/ManagerStorePicker.jsx";
import Menu from "./pages/Menu.jsx";
import OrderStatus from "./pages/OrderStatus.jsx";
import StorePicker from "./pages/StorePicker.jsx";

// Decides which page to show for each address, like MapControllerRoute.
export default function App() {
  return (
    <Routes>
      <Route path="/" element={<StorePicker />} />
      <Route path="/order/:token" element={<OrderStatus />} />
      <Route path="/manager" element={<ManagerStorePicker />} />
      <Route path="/:slug" element={<ForStore Page={Menu} />} />
      <Route path="/:slug/cart" element={<ForStore Page={Checkout} />} />
      <Route path="/:slug/kitchen" element={<ForStore Page={Kitchen} />} />
      <Route path="/:slug/board" element={<ForStore Page={Board} />} />
      <Route path="/:slug/manager" element={<ForStore Page={Manager} />} />
      <Route path="*" element={<PageNotFound />} />
    </Routes>
  );
}

// The key makes React start the page from scratch when the store changes, so
// one store's cart can never be carried over to the other.
function ForStore({ Page }) {
  const { slug } = useParams();
  return <Page key={slug} slug={slug} />;
}

function PageNotFound() {
  return <LoadingPage error={{ status: 404 }} notFoundText="Page not found" />;
}
