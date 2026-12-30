// Shown in place of a page's content until its data arrives.
export default function LoadingOrError({ error, retry }) {
  if (!error) {
    return <p role="status">Loading…</p>;
  }
  return (
    <div role="alert">
      <p>{error.message}</p>
      <button className="button" onClick={retry}>
        Try again
      </button>
    </div>
  );
}
