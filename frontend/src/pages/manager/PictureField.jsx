import { ImagePlus, Trash2 } from "lucide-react";
import { useState } from "react";

import ItemPicture from "../../components/ItemPicture.jsx";
import { shrinkPicture } from "../../pictures.js";

// Nothing is sent to the server here. The form sends it when Priya saves.
export default function PictureField({ picture, onChange, problem }) {
  const [canOpen, setCanOpen] = useState(true);

  async function handleChoose(event) {
    const file = event.target.files[0];
    event.target.value = ""; // Lets the same file be chosen again.
    if (!file) return;

    try {
      onChange(await shrinkPicture(file));
      setCanOpen(true);
    } catch {
      setCanOpen(false);
    }
  }

  const message = canOpen
    ? problem
    : "We can't open that file. Please choose a JPEG or PNG picture.";

  return (
    <div className="picture-field">
      <strong>Picture (optional)</strong>
      <div className="button-row">
        {picture && <ItemPicture url={picture} />}
        <label className="button plain small">
          <ImagePlus aria-hidden="true" size={18} />
          {picture ? "Change picture" : "Choose picture"}
          <input
            className="visually-hidden"
            type="file"
            accept="image/*"
            onChange={handleChoose}
          />
        </label>
        {picture && (
          <button
            type="button"
            className="button plain small"
            onClick={() => onChange(null)}
          >
            <Trash2 aria-hidden="true" size={18} />
            Remove picture
          </button>
        )}
      </div>
      {message && (
        <p className="problem" role="alert">
          {message}
        </p>
      )}
    </div>
  );
}
