# Pedros Order-Ahead

Order ahead on your phone and collect when it's ready, for two Pedros stores: Umhlanga and Pinetown.

## Submission

- **Live app:** https://pedros-order-ahead-vwg9.onrender.com
- **Video 1, the app in use (max 5 min):** https://www.youtube.com/watch?v=-CxzxNubUJQ 
- **Video 2, the code (max 10 min, link both parts if you split it):** https://www.youtube.com/watch?v=gMjFt6iwyLI

The free server goes to sleep when nobody uses it, so the first page can take about a minute to open.

### Screens

There are no logins, as the brief asks. Every screen has the store in its address.

| Screen | Link | How to choose the store |
|--------|------|-------------------------|
| Customer ordering | [Umhlanga](https://pedros-order-ahead-vwg9.onrender.com/umhlanga) · [Pinetown](https://pedros-order-ahead-vwg9.onrender.com/pinetown) | Tap a store on the [home page](https://pedros-order-ahead-vwg9.onrender.com) |
| Kitchen screen | [Umhlanga](https://pedros-order-ahead-vwg9.onrender.com/umhlanga/kitchen) · [Pinetown](https://pedros-order-ahead-vwg9.onrender.com/pinetown/kitchen) | Open that store's link and keep it open on the tablet |
| Manager screen | [Umhlanga](https://pedros-order-ahead-vwg9.onrender.com/umhlanga/manager) · [Pinetown](https://pedros-order-ahead-vwg9.onrender.com/pinetown/manager) | Tap a store on the [manager page](https://pedros-order-ahead-vwg9.onrender.com/manager), or **Change store** at the top |
| Collection board (TV) | [Umhlanga](https://pedros-order-ahead-vwg9.onrender.com/umhlanga/board) · [Pinetown](https://pedros-order-ahead-vwg9.onrender.com/pinetown/board) | Open that store's link on the TV |

### Run it locally

You need Git, Python 3.13 and Node 26. You don't need a database or a `.env` file: without one, the app uses a local SQLite file with sample data.

**Windows (PowerShell)**

```powershell
git clone https://github.com/codewithpreshen/pedros-order-ahead.git
cd pedros-order-ahead
python -m venv .venv
.venv\Scripts\python -m pip install -r backend/requirements.txt
npm --prefix frontend ci
npm --prefix frontend run build
.venv\Scripts\python -m uvicorn app.main:app --app-dir backend
```

**Mac or Linux:** the same, but use `python3.13 -m venv .venv`, and `.venv/bin/python` instead of `.venv\Scripts\python`.

Then open http://localhost:8000.

### Run the tests

```powershell
.venv\Scripts\python -m pytest
```

There are 245 tests and they take about 40 seconds. They use a temporary database, so they never touch real orders. GitHub also runs them on every pull request.

### What is done

| Requirement | Done / Partly / Not done | Notes |
|-------------|--------------------------|-------|
| Customer ordering and live status | Done | The order page updates by itself every 8 seconds |
| Kitchen screen | Done | Updates every 5 seconds |
| Manager: menu, sold out, day summary | Done | The summary can also cover a range of days |
| Two stores kept separate | Done | One shared menu; separate orders, kitchen, sold-out list and summary |
| Server-side rules (totals, validation, sold out, no double orders) | Done | |
| Deployed, works on a phone | Done | The tablet and TV layouts were only checked at those screen sizes in a browser, not on real devices |
| Automated tests | Partly | The server is well covered. The React screens have no automated tests; I checked them in the browser |
| Nice-to-haves (list) | Done | Collection board, item choices (flavour, and leg or breast), "order is ready" SMS printed to the server console, offline-friendly pages |

### Choices I made

**For Thandi**
- **A secret link for each order.** Order numbers are easy to guess, so the order page uses a long random address instead. Nobody can open someone else's order by trying numbers.
- **Order numbers like U-07 and P-07**, so nobody mixes up the two stores.
- **She can cancel until cooking starts.** After that the food is being made, so the server refuses.
- **If a price changes while she is ordering, the order stops** and she sees the new total first.

**For Sipho**
- **One big button per order**, for the next step only. The longest waiting order comes first.
- **All buttons lock for one second after a tap**, so a double tap can't move the wrong order.
- **No customer names or numbers.** He doesn't need them to cook, and the screen is open to anyone with the link.
- **"Not collected" asks first**, then removes an order that nobody came for.

**For Priya**
- **Only collected orders count as sales.** Customers pay at the counter, so an order that was never collected was probably never paid for. Open and not-collected orders are shown separately.
- **Changing a price never changes old orders.** Each order keeps the name and price from when it was placed.
- **Items are hidden, not deleted**, so old orders still make sense.

**For everyone**
- **Screens stop refreshing when their tab is hidden**, which saves mobile data and free database hours.
- **One mobile number can have three orders per hour at a store** that haven't been collected, to stop prank orders.

### Known issues

- **Anyone with the link can open the kitchen and manager screens** and make changes, because the brief says no logins. A real version would need a staff login.
- **The order limit is per mobile number**, and numbers aren't checked by SMS, so someone could get around it with made-up numbers.
- **No undo in the kitchen**, and staff can't cancel an order that hasn't been cooked. Only the customer can.
- **No sound or vibration** when an order comes in or is ready.
- **No opening hours**, so orders are accepted at any time.
- **If two managers edit the same item at once, the last save wins.**
- **The flavours are fixed in the code.** Priya can't change them.
- **The tests use SQLite, but the live app uses Postgres.** I also checked double taps, cancelling and the order limit on the live app, but those checks aren't automated.
- **The database changes itself when the app starts**, and can only add tables and empty columns. A bigger app would use a migration tool such as Alembic.
- **The menu is a sample.** The prices aren't Pedros' real prices.

### Declaration

I confirm that no other person wrote code or prompts for this, that all my AI chats are saved in `.logs/ai/` and summarised in AI_LOG.md, and that I can explain every part of this code.

**Name: Preshen Pillay** &nbsp;&nbsp; **Date: 01/01/2027**

---

## About the app

### How it's built

| Part | Used for |
|------|----------|
| FastAPI (Python) | The server: all the rules, and the API under `/api` |
| React with Vite | All the screens |
| Postgres on Neon | The live database. SQLite is used locally and in the tests |
| Render | One free web service that runs FastAPI, which also serves the built React pages |

```text
backend/
  app/
    main.py          Starts the app
    models.py        The database tables
    schemas.py       Checks everything that comes in
    dependencies.py  Finds the store from the address
    routers/         The API routes: customer, kitchen, manager, board
    services/        The rules: orders, kitchen, menu, summary, board, SMS
    protection.py    Request size limit and security headers
    errors.py        Safe error replies
    seed.py          Sample data for an empty database
  tests/
frontend/
  src/pages/         One file per screen
  src/components/    Pieces that screens share
  src/useApi.js      Loads and refreshes data
  public/sw.js       Keeps the customer pages working offline
```

### How the main rules work

- **Totals:** `place_order` in [orders.py](backend/app/services/orders.py) adds up the prices from the database. The browser also sends the total it showed, but only so the server can refuse if they differ.
- **Double orders:** each cart has its own random key. The server handles one order at a time per store and looks for that key first, so a second tap gets the first order back. The database also refuses a repeated key.
- **Separate stores:** every store address goes through `get_store` in [dependencies.py](backend/app/dependencies.py), and every query filters by that store. Moving another store's order gives "not found".
- **Moving orders:** `advance_order` in [kitchen.py](backend/app/services/kitchen.py) checks and changes the order in one database statement. If two people tap at the same moment, only the first tap counts.

### Settings

`DATABASE_URL` is the only setting. To use Postgres, copy `.env.example` to `.env` and fill it in there. `.env` is ignored by Git, and the live value is saved only on Render.

### Working on the screens

Start the server as above, then run `npm --prefix frontend run dev` in a second terminal and open http://localhost:5173. Changes show up without a new build.
