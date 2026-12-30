// A labelled text box, with the server's complaint underneath if there is one.
// "...inputProps" passes everything else, such as maxLength, to the input.
export default function TextField({
  label,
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
      {problem && <span className="problem">{problem}</span>}
    </label>
  );
}
