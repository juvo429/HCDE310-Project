# Context for Copilot

## Who we are
We're a pair of design students in HCDE 310, learning Python and Flask.

## How we work with AI (Stage 4: spec first)
- Don't write specs or checks for us. Before writing code, ask us for what it should do, its inputs and outputs, and 2 or 3 checks, then wait for our answer. After we write them, you may point out what's missing.
- Build in small pieces. Before you change files, tell us which ones. Don't commit.

## How we like to work
- Work in small pieces of code at a time and explain the code in a simple and direct way that is easy to understand

## Our project
Budget Meal Planner: a Flask web app for college students on a tight budget. They set a keyword and price range, see recipes with an estimated cost, save meals, and drag them onto a weekly plan that tracks a budget.
- APIs: TheMealDB (free key 1 in the URL, no published rate limit, no price data) and BLS Average Price Data (v1 needs no key; v2 needs a free key; values can be "-" when missing; U.S. average prices, staples only).
- Saved data in JSON files, no database: `ingredient_prices.json`, `budget.json`, `favorites.json`. Keys go in `.env`, read with `os.getenv()`.
- Only `meal_id` is stored for meals; details are re-fetched from TheMealDB. Totals and remaining budget are recalculated, never saved.
- Files: `app.py`, `meals.py`, `prices.py`, `costs.py`, `storage.py`, `templates/`, `static/style.css`, `static/plan.js`.

## Not decided yet
- The ingredient-to-BLS lookup table and unit conversions (we write these ourselves)
- Drag and drop vs. a day dropdown as the main way to plan
- BLS v1 vs. v2
- How out-of-town testers will run a localhost app

## Wrap up
When we say "wrap up": add an entry to ai_use.md with the date and the files and functions you wrote or changed, one line each, starting with "AI draft: check me." Leave "Reflection:" blank. Suggest a commit message. Don't commit until we say yes.