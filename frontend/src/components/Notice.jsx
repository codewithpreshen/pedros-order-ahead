import { CircleAlert, Info } from "lucide-react";

// A message box. role="alert" makes screen readers read a problem out at once.
export default function Notice({ isProblem = false, children }) {
  const Icon = isProblem ? CircleAlert : Info;
  return (
    <div
      className={isProblem ? "notice problem-notice" : "notice"}
      role={isProblem ? "alert" : undefined}
    >
      <Icon aria-hidden="true" />
      <div>{children}</div>
    </div>
  );
}
