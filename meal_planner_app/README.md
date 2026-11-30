# Meal Budget Flask App

## Run on Windows
1. Install Python if needed.
2. Open a terminal in this folder.
3. Run `py -m pip install -r requirements.txt`
4. Run `py app.py`
5. Open http://127.0.0.1:5000

The app uses TheMealDB live API for meal search and recipe details. Favorite IDs and the meal plan persist locally in `favorites.json` and `meal_plan.json`.


## Cost estimates
Ingredient costs are intentionally approximate demo estimates from a small ingredient keyword price table in `app.py`. They are not live grocery prices and don't reflect exact recipe quantities. Replace this table with the team's BLS-based pricing model before representing the costs as researched prices.
