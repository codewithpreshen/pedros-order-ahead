import LoadingOrError from "./LoadingOrError.jsx";
import TopBar from "./TopBar.jsx";

// A whole page for when there is nothing to show yet. It takes the same props
// as LoadingOrError.
export default function LoadingPage(props) {
  return (
    <>
      <TopBar />
      <main className="page">
        <LoadingOrError {...props} />
      </main>
    </>
  );
}
