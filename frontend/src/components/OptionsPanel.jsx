import { ShoppingBag, X } from "lucide-react";
import { useEffect, useRef, useState } from "react";

import { formatRand } from "../money.js";
import { getAddOns, hasBasting, isBasting } from "../options.js";
import { MAX_QUANTITY } from "../useCart.js";
import QuantityPicker from "./QuantityPicker.jsx";
import TextField from "./TextField.jsx";

// Asks how the customer wants their chicken, and offers a side and a drink.
export default function OptionsPanel({ item, menu, cart, onClose }) {
  const dialog = useRef(null);
  // Nothing is chosen for the customer, so nobody gets a flavour by accident.
  const [piece, setPiece] = useState(null);
  const [flavour, setFlavour] = useState(null);
  const [extraBasting, setExtraBasting] = useState(false);
  const [wellDone, setWellDone] = useState(false);
  const [note, setNote] = useState("");
  const [addOns, setAddOns] = useState([]);
  const [quantity, setQuantity] = useState(1);

  // showModal keeps the keyboard inside the panel, and Escape closes it.
  useEffect(() => {
    dialog.current.showModal();
  }, []);

  const canHaveExtraBasting = flavour !== null && hasBasting(flavour);
  const totalCents = addOns.reduce(
    (total, addOn) => total + addOn.price_cents,
    item.price_cents * quantity,
  );

  function toggleAddOn(addOn) {
    setAddOns((old) =>
      old.includes(addOn)
        ? old.filter((other) => other !== addOn)
        : [...old, addOn],
    );
  }

  function addToCart(event) {
    event.preventDefault();
    cart.add(item.id, quantity, {
      piece,
      flavour,
      extra_basting: canHaveExtraBasting && extraBasting,
      well_done: wellDone,
      note: note.trim(),
    });
    // Sides and drinks are ordinary items, with their own line in the cart.
    for (const addOn of addOns) cart.add(addOn.id);
    onClose();
  }

  function flavourGroup(title, hint, flavours) {
    return (
      <div className="option-group">
        <h4>
          {title} <span className="hint">{hint}</span>
        </h4>
        <div className="option-grid pairs">
          {flavours.map((option) => (
            <Option
              key={option}
              type="radio"
              name="flavour"
              required
              aria-label={option}
              label={shorten(option, title)}
              checked={flavour === option}
              onChange={() => setFlavour(option)}
            />
          ))}
        </div>
      </div>
    );
  }

  function addOnSection(title, category) {
    const items = getAddOns(menu, category);
    if (items.length === 0) return null;
    return (
      <fieldset>
        <legend>{title}</legend>
        <div className="option-grid">
          {items.map((addOn) => (
            <Option
              key={addOn.id}
              type="checkbox"
              label={addOn.name}
              price={`+${formatRand(addOn.price_cents)}`}
              checked={addOns.includes(addOn)}
              onChange={() => toggleAddOn(addOn)}
            />
          ))}
        </div>
      </fieldset>
    );
  }

  return (
    <dialog
      ref={dialog}
      className="options-panel"
      aria-labelledby="options-title"
      onClose={onClose}
    >
      <form onSubmit={addToCart}>
        <header>
          <div>
            <h2 id="options-title">{item.name}</h2>
            <span className="price">{formatRand(item.price_cents)}</span>
          </div>
          <button
            type="button"
            className="close-button"
            aria-label="Close"
            onClick={onClose}
          >
            <X aria-hidden="true" strokeWidth={3} />
          </button>
        </header>

        <div className="options-body">
          {item.needs_piece && (
            <fieldset>
              <legend>
                Chicken piece <span className="tag">Choose one</span>
              </legend>
              <div className="option-grid pairs">
                {menu.pieces.map((option) => (
                  <Option
                    key={option}
                    type="radio"
                    name="piece"
                    required
                    label={option}
                    checked={piece === option}
                    onChange={() => setPiece(option)}
                  />
                ))}
              </div>
            </fieldset>
          )}

          <fieldset>
            <legend>
              Chicken flavour <span className="tag">Choose one</span>
            </legend>
            {flavourGroup("Basting", "Sauce", menu.flavours.filter(isBasting))}
            {flavourGroup(
              "Sprinkle",
              "Dry spice",
              menu.flavours.filter((option) => !isBasting(option)),
            )}
          </fieldset>

          <fieldset>
            <legend>Preparation</legend>
            <div className="option-grid pairs">
              <Option
                type="checkbox"
                label="Well done"
                checked={wellDone}
                onChange={() => setWellDone(!wellDone)}
              />
              {canHaveExtraBasting && (
                <Option
                  type="checkbox"
                  label="Extra basting"
                  checked={extraBasting}
                  onChange={() => setExtraBasting(!extraBasting)}
                />
              )}
            </div>
          </fieldset>

          {addOnSection("Add a side", "Sides")}
          {addOnSection("Add a drink", "Drinks")}

          <TextField
            label="Special instructions (optional)"
            hint="For an allergy, please speak to the store before you order."
            value={note}
            onChange={setNote}
            required={false}
            maxLength={100}
            placeholder="For example, no tomato"
          />
        </div>

        <footer>
          <QuantityPicker
            name={item.name}
            quantity={quantity}
            min={1}
            max={MAX_QUANTITY - cart.quantityOf(item.id)}
            onChange={setQuantity}
          />
          <button className="button">
            <ShoppingBag aria-hidden="true" size={20} />
            Add · {formatRand(totalCents)}
          </button>
        </footer>
      </form>
    </dialog>
  );
}

// Under the heading "Basting", "Hot Basting" only needs to say "Hot".
function shorten(flavour, heading) {
  return flavour.startsWith("No ") ? flavour : flavour.replace(` ${heading}`, "");
}

function Option({ label, price, ...inputProps }) {
  return (
    <label className="option">
      <input {...inputProps} />
      <span>{label}</span>
      {price && <span className="option-price">{price}</span>}
    </label>
  );
}
