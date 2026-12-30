import { Pencil, Plus } from "lucide-react";
import { useEffect, useState } from "react";

import { putJson } from "../../api.js";
import ItemPicture from "../../components/ItemPicture.jsx";
import Notice from "../../components/Notice.jsx";
import Toast from "../../components/Toast.jsx";
import { formatRand } from "../../money.js";
import ItemForm from "./ItemForm.jsx";

const NEW_ITEM = "new";
const TOAST_MS = 4000;

export default function MenuEditor({ menu, managerPath, onSaved }) {
  // The id of the item being edited, NEW_ITEM, or null for none.
  const [editing, setEditing] = useState(null);

  // When the last save happened, or null once its message has gone.
  const [savedAt, setSavedAt] = useState(null);

  useEffect(() => {
    if (savedAt === null) return;
    const timer = setTimeout(() => setSavedAt(null), TOAST_MS);
    return () => clearTimeout(timer);
  }, [savedAt]);

  function handleSaved() {
    setEditing(null);
    setSavedAt(Date.now());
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
      <div className="page-title">
        <h2>Menu</h2>
        {editing !== NEW_ITEM && (
          <button className="button" onClick={() => setEditing(NEW_ITEM)}>
            <Plus aria-hidden="true" size={18} strokeWidth={3} />
            Add an item
          </button>
        )}
      </div>
      <Notice>
        <strong>Sold out</strong> is only for {menu.store.name}. Names, prices,
        pictures and hidden items change at <strong>both stores</strong>.
      </Notice>
      {editing === NEW_ITEM && <ItemForm {...formProps} />}
      <Toast message={savedAt && "Saved for both stores"} />

      {menu.categories.map((category) => (
        <section key={category} className="card">
          <h3 className="category-title">{category}</h3>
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
    <div className={item.is_active ? "item-row" : "item-row hidden-item"}>
      <ItemPicture url={item.image_url} category={item.category} />
      <div className="item-details">
        <h4>{item.name}</h4>
        <span className="price">{formatRand(item.price_cents)}</span>
        {!item.is_active && <p className="hint">Hidden from customers</p>}
        {hasFailed && (
          <p className="problem" role="alert">
            Not saved. Please try again.
          </p>
        )}
      </div>
      <div className="item-buttons">
        {item.is_active && (
          <button
            className={item.sold_out ? "sale-switch" : "sale-switch on-sale"}
            aria-label={`${item.name}: ${item.sold_out ? "sold out" : "on sale"}. Tap to change.`}
            disabled={isSaving}
            onClick={toggleSoldOut}
          >
            {item.sold_out ? "Sold out" : "On sale"}
          </button>
        )}
        <button
          className="button small plain edit-button"
          aria-label={`Edit ${item.name}`}
          onClick={onEdit}
        >
          <Pencil aria-hidden="true" size={16} />
          <span>Edit</span>
        </button>
      </div>
    </div>
  );
}
