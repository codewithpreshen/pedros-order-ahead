// A labelled text box, with a hint and any problem from the server underneath.
// "...inputProps" passes everything else, such as maxLength, to the input.
export default function TextField({
  label,
  hint,
  value,
  onChange,
  problem,
  ...inputProps
}) {
  return (
    <label className="field">
      {label}
      <input
        required
        value={value}
        onChange={(event) => onChange(event.target.value)}
        aria-invalid={Boolean(problem)}
        {...inputProps}
      />
      {hint && <span className="hint">{hint}</span>}
      {problem && (
        <span className="problem" role="alert">
          {problem}
        </span>
      )}
    </label>
  );
}
