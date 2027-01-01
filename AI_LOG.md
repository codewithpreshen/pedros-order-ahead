# AI Log

Your own short account of how you worked with AI. Your saved chats in `.logs/ai/` are the evidence; this is where you show your judgement. Honest beats polished.

**Name:** Preshen Pillay

## Tools I used

- **Claude Code** (desktop app) was the only AI tool. It wrote almost all of the code and tests, and most of the commit messages. I set the rules for working, made the choices, tried the app, and reviewed and merged the pull requests.
- I used it in two chats: one to build the app, and a second one to review the repo without changing it.

## Sessions

Times are South African. Most of this is one long chat that I split into blocks of work.

**Day 1 (30 Dec), 13:35, planning and first version**
- Asked for: a plan before any code, small steps, tests as we go, and a first deploy on day 1.
- Decided: JavaScript, no PIN on the staff screens, and a new branch and pull request for each section.
- Checked by: tests, and opening the live link after deploying.
- Saved chat: `.logs/ai/2026-12-30-claude-code.md`

**Day 1, 14:31, ordering**
- Asked for: the ordering rules with tests, then the cart, checkout and order page.
- Changed: broken requests crashed the server, and two quick taps could lose a cart item. Both were fixed.
- Checked by: tests for fake prices, sold-out items and double taps, then ordering on the live app.
- Saved chat: same file

**Day 1, 15:03, kitchen and manager screens**
- Asked for: both screens, then a store chooser, a from and to date, and pictures for menu items.
- Changed: how sales are counted (see number 1 below). The first manager screen had only one date and no way to switch stores, so I asked for both. I also noticed that the store page had no link back to my last order.
- Checked by: placing a live order on my own device while watching the kitchen screen on my desktop.
- Saved chat: same file

**Day 1, 17:50, redesign and chicken options**
- Asked for: a new look that matches the Pedros brand, a kitchen screen that stays clear when it's busy, and flavour choices with suggestions for extras.
- Changed: I had customer names taken off the kitchen screen, and "not started" and "in progress" added.
- Checked by: looking at every screen at phone, tablet and desktop sizes.
- Saved chat: same file

**Day 2 (31 Dec), 10:48, "order is ready" SMS**
- Asked for: the SMS from the nice-to-have list, printed to the server console.
- Kept: the mobile number is partly hidden in the printed message.
- Checked by: tests.
- Saved chat: `.logs/ai/2026-12-31-claude-code.md`

**Day 2, 10:59, review in a second chat**
- Asked for: a review of the whole repo against the brief, without changing anything.
- Got: a list of gaps, such as no way to cancel, no limit on orders and no security headers. I took that list back to the main chat and chose which ones to fix.
- Later, in the same chat: how to run the tests on GitHub, which I set up myself with its steps, and the idea for a "Not collected" button.
- Checked by: both GitHub checks passing on the pull request.
- Saved chat: `.logs/ai/2026-12-31-claude-code-review.md`

**Day 2, 11:34, closing the gaps**
- Asked for: cancelling (but not once cooking has started), limits on spam orders, security headers, order numbers like U-01, store addresses, the logo, the TV board, offline pages and the "Not collected" button.
- Left out: undo in the kitchen, sounds and opening hours. They're in the README under known issues.
- Checked by: tests, and trying each feature on the live app after merging.
- Saved chat: `.logs/ai/2026-12-31-claude-code.md`

**Day 2, 14:07, README and this log**
- Asked for: a draft of the README and the facts in this log, taken from the code and the saved chats.
- Mine: the reflection and the declaration.
- Saved chat: `.logs/ai/2026-12-31-claude-code.md`

## Three times the AI was wrong

1. **It counted unpaid orders as sales.** Claude first suggested that Priya's sales total should include every order placed. I said yes at first, then stopped it and asked what the other options were. When it compared them, it said its first suggestion was wrong: customers pay at the counter, so an order nobody collected was probably never paid for, and the total wouldn't match the till. Only collected orders count now.
2. **It hid customer names but still sent them.** I asked for names to be taken off the kitchen screen. Claude removed them from the page, but the server was still sending every name to a screen that anyone can open. This came up when I asked for everything to be checked again. The server no longer sends names, and a test checks this. Hiding something on a page doesn't make it private.
3. **It trusted a default that crashed.** Some broken requests gave a server error instead of a clear message. The framework's normal error reply also repeated what was sent, including the customer's mobile number. Claude found this when testing its own code with bad input. `errors.py` fixes both, and tests cover them.

Some smaller ones:
- It pushed a commit while one of its new tests was failing. The app was fine, but the test failed at random. The next commit fixes it.
- Its first tests for cancelling still passed after a rule was removed on purpose, so they had to be made stricter.
- The kitchen buttons and the TV board both ran off the screen at some sizes. All the tests passed, and it only showed when looking at the page.

## Reflection (100 to 200 words)

I built an order-ahead app for two Pedros stores, with customer, kitchen and manager screens. AI helped accelerate development, particularly because I have experience with C# MVC and SQL but am newer to Python and React. I used Claude to plan the work, define the app's behaviour, guide implementation, test it on my own devices and review and merge each pull request. Claude assisted with much of the code and test generation, while I remained responsible for the overall direction and functionality.

During development, I identified two important issues. First, the initial approach suggested counting every order as a sale, which would have affected reporting accuracy. Second, when I requested that customer names be removed from the kitchen screen, they were hidden from the interface but were still being sent by the server.

Going forward, I would focus on reviewing and understanding the code throughout development, evaluating AI suggestions against the application's requirements, and incorporating PostgreSQL testing earlier to ensure the development environment aligns with the live application.
