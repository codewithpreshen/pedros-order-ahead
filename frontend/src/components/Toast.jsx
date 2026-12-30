import { Check } from "lucide-react";

// A short message at the bottom of the screen. The box is always there, even
// when empty, because screen readers only announce changes inside it.
export default function Toast({ message }) {
  return (
    <div className="toast-area" role="status">
      {message && (
        <p className="toast">
          <Check aria-hidden="true" strokeWidth={3} />
          {message}
        </p>
      )}
    </div>
  );
}
