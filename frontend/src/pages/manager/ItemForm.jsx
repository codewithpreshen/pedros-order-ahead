import { useState } from "react";

import { isShownAtField, postJson, putJson } from "../../api.js";
import Notice from "../../components/Notice.jsx";
import TextField from "../../components/TextField.jsx";
import { parseRand } from "../../money.js";
import { getNewPictureData } from "../../pictures.js";
import PictureField from "./PictureField.jsx";

// The fields that show their own problem.
const FIELD_NAMES = ["name", "description", "price_cents", "new_image"];

// Adds a new item, or changes one if "item" is given.
export default function ItemForm({
  item,
  managerPath,
  categories,
  onSaved,
  onCancel,
}) {
  const [name, setName] = useState(item?.name ?? "");
  const [description, setDescription] = useState(item?.description ?? "");
  const [category, setCategory] = useState(item?.category ?? categories[0]);
  const [price, setPrice] = useState(
    item ? (item.price_cents / 100).toFixed(2) : "",
  );
  const [picture, setPicture] = useState(item?.image_url ?? null);
  const [isActive, setIsActive] = useState(item?.is_active ?? true);
  const [needsPiece, setNeedsPiece] = useState(item?.needs_piece ?? false);
  const [isSaving, setIsSaving] = useState(false);
  const [error, setError] = useState(null);

  async function save(event) {
    event.preventDefault();
    if (isSaving) return;

    const priceCents = parseRand(price);
    if (priceCents === null) {
      setError({ fields: { price_cents: "Type a price like 79.90." } });
      return;
    }

    setIsSaving(true);
    setError(null);
    const data = {
      name,
      description,
      category,
      price_cents: priceCents,
      is_active: isActive,
      needs_piece: category === "Chicken" && needsPiece,
      new_image: getNewPictureData(picture),
      remove_image: picture === null,
    };
    try {
      if (item) {
        await putJson(`${managerPath}/menu/${item.id}`, data);
      } else {
        await postJson(`${managerPath}/menu`, data);
      }
      onSaved(); // Closes this form.
    } catch (problem) {
      setError(problem);
      setIsSaving(false);
    }
  }

  return (
    <form className="card form item-form" onSubmit={save}>
      <h3>{item ? `Edit ${item.name}` : "New item"}</h3>
      <TextField
        label="Name"
        value={name}
        onChange={setName}
        problem={error?.fields?.name}
        maxLength={80}
      />
      <TextField
        label="Description (optional)"
        value={description}
        onChange={setDescription}
        problem={error?.fields?.description}
        maxLength={200}
        required={false}
      />
      <label className="field">
        Category
        <select
          value={category}
          onChange={(event) => setCategory(event.target.value)}
        >
          {categories.map((option) => (
            <option key={option}>{option}</option>
          ))}
        </select>
      </label>
      {category === "Chicken" && (
        <label className="checkbox">
          <input
            type="checkbox"
            checked={needsPiece}
            onChange={(event) => setNeedsPiece(event.target.checked)}
          />
          Customer chooses leg or breast
        </label>
      )}
      <TextField
        label="Price in rand"
        value={price}
        onChange={setPrice}
        problem={error?.fields?.price_cents}
        maxLength={12}
        inputMode="decimal"
      />
      <PictureField
        picture={picture}
        onChange={setPicture}
        problem={error?.fields?.new_image}
      />
      <label className="checkbox">
        <input
          type="checkbox"
          checked={isActive}
          onChange={(event) => setIsActive(event.target.checked)}
        />
        Show to customers
      </label>

      {error?.message && !isShownAtField(error, FIELD_NAMES) && (
        <Notice isProblem>{error.message}</Notice>
      )}
      <div className="button-row">
        <button className="button" disabled={isSaving}>
          {isSaving ? "Saving…" : "Save for both stores"}
        </button>
        <button type="button" className="button plain" onClick={onCancel}>
          Cancel
        </button>
      </div>
    </form>
  );
}
