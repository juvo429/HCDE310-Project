# Context for Copilot

## Who we are
We're a group of design students in HCDE 310, learning Python and Flask.

## How we work with AI (Stage 4: spec first)
- Don't write specs or checks for us. Before writing code, ask us for what it should do, its inputs and outputs, and 2 or 3 checks, then wait for our answer. After we write them, you may point out what's missing.
- Build in small pieces. Before you change files, tell us which ones. Don't commit.

## How we like to work
- Work in small pieces of code at a time and explain the code in a simple and direct way that is easy to understand
- Use beginner-friendly Python and Flask code. Avoid unnecessarily complicated solutions.
- Keep existing features and the current website design unless we ask you to change them.
- When fixing bugs, explain what caused the problem and how the fix works.
- Don't rewrite large sections of code when a small change will work.

## Our project
Budget Meal Planner: a Flask web app for college students on a tight budget. They set a keyword and maximum price, see recipes with an estimated cost, save meals, and add them onto a weekly plan that tracks a budget.

- APIs: TheMealDB (free key 1 in the URL, provides recipe information) and BLS Average Price Data (v1 needs no key, provides U.S. average grocery prices; values can be "-" when missing).
- Supplemental ingredient prices: A local JSON file with additional ingredient prices based on Gemini-assisted research. The app checks BLS prices first and uses supplemental prices when BLS cannot price an ingredient.
- Saved data in JSON files: ingredient_prices.json and supplemental_ingredient_prices.json. Favorites and meal plans are stored in each visitor's Flask session cookie.
- Only meal IDs are stored for favorites and meal plans; recipe details are fetched from TheMealDB. Meal plan totals and remaining budgets are recalculated rather than saved.
- Files: app.py, requirements.txt, README.md, templates/, static/style.css, static/app.js, ingredient_prices.json, supplemental_ingredient_prices.json, favorites.json, meal_plan.json.
- The main Flask routes, API requests, price lookups, cost calculations, and session handling are currently in app.py. Check the existing code before assuming a feature is in a separate file.
- The project is deployed on Vercel. Its Root Directory is meal_planner_app. The Flask secret key uses the environment variable FLASK_SECRET_KEY.

## Not decided yet/Still in works
- Additional ingredient to BLS price matches and the unit conversions 
- Reaching a 80%+ estimated ingredient costs across the platform

## Wrap up
When we say "wrap up": add an entry to ai_use.md with the date and the files and functions you wrote or changed, one line each, starting with "AI draft: check me." Leave "Reflection:" blank. Suggest a commit message. Don't commit until we say yes.