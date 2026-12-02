# Lemonade Stand (budgeting game)

Offline single-folder game. Open `index.html` in a browser. No server, no accounts, no tracking.

## Play

1. Pick 7, 10, or 14 days (optional seed for a repeatable run).
2. Each day: buy lemons / sugar / cups from cash on hand, set a cup price, open the stand.
3. Weather and a street event card change demand.
4. Books show revenue, COGS, profit, and balance, plus one money lesson.
5. End screen: score (day-normalized profit + cups sold, never below 0 — not cash held) and one takeaway.
6. Toggle ES/EN. Money is integer cents (`-$19.95` when negative).

## Files

| File | Role |
|---|---|
| `index.html` | UI |
| `game-logic.js` | Pure rules (browser + Node) |
| `game-logic.test.js` | Seeded / cash / price-extreme checks |

```bash
node games/lemonade-stand/game-logic.test.js
```

In the portal: Games → 🍋 Lemonade Stand (`lemonade_ui.py` inlines `game-logic.js` into this page; tests in `tests/test_lemonade_ui.py`).
