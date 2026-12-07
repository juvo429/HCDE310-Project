# Meal Budget Flask App

## Run on Windows
1. Install Python and VS Code if needed.
2. Clone the GitHub repository here: https://github.com/juvo429/HCDE310-Project.git
    - Click on the green "Code" button and copy the HTTPS URL.
    - In VS Code: Ctrl+Shift+P 
    - Type `Git: Clone`
    - Paste the URL you just copied.
    - Pick a place to keep it (for example, Documents).
    - Open the repo when VS Code asks.
    - If VS Code asks you to sign in to GitHub, allow it.
3. Open a terminal in this folder. (Make sure it says 'HCDE310-Project/meal_planner_app', if you're only in HCDE310-Project then run `cd meal_planner_app`)
4. Run `py -m pip install -r requirements.txt` to install the required packages.
5. Run `py app.py` 
6. Open http://127.0.0.1:5000

## Run on Mac
1. Install Python 3 and VS Code if needed.
2. Clone the GitHub repository here: https://github.com/juvo429/HCDE310-Project.git
    - Click on the green "Code" button and copy the HTTPS URL.
    - In VS Code: Cmd+Shift+P 
    - Type `Git: Clone`
    - Paste the URL you just copied.
    - Pick a place to keep it (for example, Documents).
    - Open the repo when VS Code asks.
    - If VS Code asks you to sign in to GitHub, allow it.
3. Open a terminal in this folder. (Make sure it says 'HCDE310-Project\meal_planner_app', if you're only in HCDE310-Project then run `cd meal_planner_app`)
4. Run `python3 -m pip install -r requirements.txt` to install the required packages.
5. Run `python3 app.py` 
6. Open http://127.0.0.1:5000

The app uses TheMealDB live API for meal search and recipe details. Favorite IDs and the meal plan are stored in each visitor's browser (a signed Flask session cookie that lasts a year), so every user has their own and nothing is written on the server.

## Deploy on Vercel
1. Import the repo in Vercel and set **Root Directory** to `meal_planner_app`. Vercel detects Flask from `app.py` automatically; no `vercel.json` is needed.
2. Add an environment variable `FLASK_SECRET_KEY` set to a long random string (e.g. from `py -c "import secrets; print(secrets.token_hex(32))"`). Changing it later resets everyone's saved recipes and plans.
3. Deploy.


## Cost estimates
Ingredient costs are intentionally approximate demo estimates from a small ingredient keyword price table in `app.py`. They are not live grocery prices and don't reflect exact recipe quantities. Replace this table with the team's BLS-based pricing model before representing the costs as researched prices.
