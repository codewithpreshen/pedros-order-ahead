import { useState } from "react";

import { putJson } from "../../api.js";
import ItemPicture from "../../components/ItemPicture.jsx";
import { formatRand } from "../../money.js";
import ItemForm from "./ItemForm.jsx";

const NEW_ITEM = "new";

export default function MenuEditor({ menu, managerPath, onSaved }) {
  // The id of the item being edited, NEW_ITEM, or null for none.
  const [editing, setEditing] = useState(null);

  function handleSaved() {
    setEditing(null);
    onSaved();
  }

  const formProps = {
    managerPath,
    categories: menu.categories,
    onSaved: handleSaved,
    onCancel: () => setEditing(null),
  };

  return (
    <>
      <p className="notice">
        <strong>Sold out</strong> is only for {menu.store.name}. Names, prices
        and hidden items change at <strong>both stores</strong>.
      </p>

      {editing === NEW_ITEM ? (
        <ItemForm {...formProps} />
      ) : (
        <button className="button" onClick={() => setEditing(NEW_ITEM)}>
          Add an item
        </button>
      )}

      {menu.categories.map((category) => (
        <section key={category}>
          <h2>{category}</h2>
          <ul className="plain-list">
            {menu.items
              .filter((item) => item.category === category)
              .map((item) => (
                <li key={item.id}>
                  {editing === item.id ? (
                    <ItemForm {...formProps} item={item} />
                  ) : (
                    <ItemRow
                      item={item}
                      managerPath={managerPath}
                      onEdit={() => setEditing(item.id)}
                      onSaved={onSaved}
                    />
                  )}
                </li>
              ))}
          </ul>
        </section>
      ))}
    </>
  );
}

function ItemRow({ item, managerPath, onEdit, onSaved }) {
  const [isSaving, setIsSaving] = useState(false);
  const [hasFailed, setHasFailed] = useState(false);

  async function toggleSoldOut() {
    setIsSaving(true);
    setHasFailed(false);
    try {
      await putJson(`${managerPath}/menu/${item.id}/sold-out`, {
        sold_out: !item.sold_out,
      });
      onSaved();
    } catch {
      setHasFailed(true);
    }
    setIsSaving(false);
  }

  return (
    <div className="item-row manager-row">
      <ItemPicture url={item.image_url} />
      <div className="item-details">
        <h3>{item.name}</h3>
        <strong>{formatRand(item.price_cents)}</strong>
        {!item.is_active && <p>Hidden from customers</p>}
        {hasFailed && (
          <p className="problem" role="alert">
            Not saved. Please try again.
          </p>
        )}
      </div>
      <div className="row-buttons">
        {item.is_active && (
          <button
            className={item.sold_out ? "button small" : "button small on-sale"}
            aria-label={`${item.name}: ${item.sold_out ? "sold out" : "on sale"}. Tap to change.`}
            disabled={isSaving}
            onClick={toggleSoldOut}
          >
            {item.sold_out ? "Sold out" : "On sale"}
          </button>
        )}
        <button
          className="button small plain"
          aria-label={`Edit ${item.name}`}
          onClick={onEdit}
        >
          Edit
        </button>
      </div>
    </div>
  );
}
