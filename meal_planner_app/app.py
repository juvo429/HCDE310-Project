from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
import calendar
import json
import math
import os
import random
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta
from fractions import Fraction

import requests

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "local-development-key")

DATA_DIR = os.path.dirname(os.path.abspath(__file__))
FAVORITES_FILE = os.path.join(DATA_DIR, "favorites.json")
PLAN_FILE = os.path.join(DATA_DIR, "meal_plan.json")
PRICE_FILE = os.path.join(DATA_DIR, "ingredient_prices.json")
GEMINI_PRICE_FILE = os.path.join(DATA_DIR, "supplemental_ingredient_prices.json")

MEALDB_API = "https://www.themealdb.com/api/json/v1/1"
BLS_API = "https://api.bls.gov/publicAPI/v1/timeseries/data"

# BLS Average Price series. BLS prices are U.S. city averages, not local store quotes.
# Each price is for the retail unit listed below.
BLS_ITEMS = {
    "APU0000708111": {"item_name": "Eggs, grade A, large", "unit": "dozen", "price_unit": "per dozen"},
    "APU0000706111": {"item_name": "Chicken, fresh, whole", "unit": "lb", "price_unit": "per lb"},
    "APU0000FF1101": {"item_name": "Chicken breast, boneless", "unit": "lb", "price_unit": "per lb"},
    "APU0000703112": {"item_name": "Ground beef, 100% beef", "unit": "lb", "price_unit": "per lb"},
    "APU0000704111": {"item_name": "Bacon, sliced", "unit": "lb", "price_unit": "per lb"},
    "APU0000704211": {"item_name": "Pork chops, center cut", "unit": "lb", "price_unit": "per lb"},
    "APU0000709112": {"item_name": "Milk, fresh, whole, fortified", "unit": "gallon", "price_unit": "per gallon"},
    "APU0000701312": {"item_name": "Rice, white, long grain, uncooked", "unit": "lb", "price_unit": "per lb"},
    "APU0000701322": {"item_name": "Spaghetti and macaroni", "unit": "lb", "price_unit": "per lb"},
    "APU0000701111": {"item_name": "Flour, white, all purpose", "unit": "lb", "price_unit": "per lb"},
    "APU0000702111": {"item_name": "Bread, white, pan", "unit": "lb", "price_unit": "per lb"},
    "APU0000711211": {"item_name": "Bananas", "unit": "lb", "price_unit": "per lb"},
    "APU0000712311": {"item_name": "Tomatoes, field grown", "unit": "lb", "price_unit": "per lb"},
    "APU0000712112": {"item_name": "Potatoes, white", "unit": "lb", "price_unit": "per lb"},
    "APU0000715211": {"item_name": "Sugar, white", "unit": "lb", "price_unit": "per lb"},
    "APU0000710212": {"item_name": "Cheddar cheese, natural", "unit": "lb", "price_unit": "per lb"},
}

# Match specific ingredients before broader words such as "chicken" or "cheese".
INGREDIENT_SERIES = [
    ("chicken breast", "APU0000FF1101"),
    ("ground beef", "APU0000703112"),
    ("beef mince", "APU0000703112"),
    ("minced beef", "APU0000703112"),
    ("pork chop", "APU0000704211"),
    ("bacon", "APU0000704111"),
    ("egg", "APU0000708111"),
    ("whole milk", "APU0000709112"),
    ("milk", "APU0000709112"),
    ("rice", "APU0000701312"),
    ("spaghetti", "APU0000701322"),
    ("macaroni", "APU0000701322"),
    ("pasta", "APU0000701322"),
    ("flour", "APU0000701111"),
    ("bread", "APU0000702111"),
    ("banana", "APU0000711211"),
    ("tomato", "APU0000712311"),
    ("potato", "APU0000712112"),
    ("sugar", "APU0000715211"),
    ("cheddar", "APU0000710212"),
    ("chicken", "APU0000706111"),
]

_price_cache = None
_bls_attempted_series = set()


def load_json(path, default):
    """Load saved JSON data, using the default when the file does not exist yet."""
    try:
        with open(path, "r", encoding="utf-8") as file:
            return json.load(file)
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def save_json(path, data):
    """Save data as readable JSON."""
    with open(path, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=2)


def load_price_cache():
    global _price_cache
    if _price_cache is None:
        _price_cache = load_json(PRICE_FILE, {"updated_month": None, "prices": {}})
    return _price_cache


def latest_numeric_observation(series_data):
    """Return the newest numeric monthly observation, skipping annual averages and '-'.

    BLS returns observations newest first. A dash means that month has no published
    price, so continue until a numeric month is found.
    """
    for observation in series_data:
        period_code = observation.get("period", "")
        value = observation.get("value", "")
        if not period_code.startswith("M") or period_code == "M13":
            continue
        try:
            price = float(value)
        except (TypeError, ValueError):
            continue
        return {
            "price": price,
            "period": f"{observation.get('periodName', '').strip()} {observation.get('year', '')}".strip(),
        }
    return None


def refresh_bls_prices(series_ids=None, force=False):
    """Fetch requested monthly BLS average prices and cache them in ingredient_prices.json.

    BLS API version 1 supports an unregistered multi-series POST with up to 25
    series IDs. Only series needed by current recipes are requested, then cached
    for the month so normal page visits do not repeatedly call BLS.
    Older cached values remain available if BLS is temporarily unavailable.
    """
    global _price_cache, _bls_attempted_series

    cache = load_price_cache()
    current_month = datetime.now().strftime("%Y-%m")
    requested_ids = list(series_ids) if series_ids is not None else list(BLS_ITEMS)

    updated_prices = dict(cache.get("prices", {}))
    series_to_fetch = []

    for series_id in requested_ids:
        if series_id not in BLS_ITEMS:
            continue
        existing = updated_prices.get(series_id, {})
        if not force and existing.get("fetched_month") == current_month:
            continue
        if not force and series_id in _bls_attempted_series:
            continue
        series_to_fetch.append(series_id)

    if not series_to_fetch:
        return cache

    # Mark before the request so a temporary outage does not cause repeated
    # requests for every ingredient on the same page.
    _bls_attempted_series.update(series_to_fetch)

    try:
        response = requests.post(
            f"{BLS_API}/",
            json={"seriesid": series_to_fetch},
            timeout=10,
        )
        response.raise_for_status()
        payload = response.json()
        if payload.get("status") != "REQUEST_SUCCEEDED":
            return cache

        series_list = payload.get("Results", {}).get("series", [])
        for series in series_list:
            series_id = series.get("seriesID")
            if series_id not in series_to_fetch:
                continue

            observation = latest_numeric_observation(series.get("data", []))
            if observation is None:
                continue

            item = BLS_ITEMS[series_id]
            updated_prices[series_id] = {
                "series_id": series_id,
                "item_name": item["item_name"],
                "price": observation["price"],
                "unit": item["price_unit"],
                "period": observation["period"],
                "fetched_month": current_month,
            }

        if updated_prices != cache.get("prices", {}):
            cache = {"updated_month": current_month, "prices": updated_prices}
            save_json(PRICE_FILE, cache)
            _price_cache = cache
    except (requests.RequestException, ValueError, KeyError, TypeError):
        # Keep older cached values and let the rest of the app continue working.
        return cache

    return cache


def find_bls_series(ingredient_name):
    lower_name = ingredient_name.lower()
    # Do not mistake eggplant for eggs or stocks/broths for whole chicken.
    if "stock" in lower_name or "broth" in lower_name:
        return None
    # These BLS series describe specific forms of the food, not all variations.
    if "rice" in lower_name and any(term in lower_name for term in ("brown", "sushi", "short grain", "noodle", "rice paper")):
        return None
    if "milk" in lower_name and any(term in lower_name for term in ("skim", "nonfat", "low fat", "2%", "2 percent")):
        return None
    if "tomato" in lower_name and any(term in lower_name for term in ("canned", "paste", "puree", "sauce")):
        return None
    if "sugar" in lower_name and "brown" in lower_name:
        return None
    for keyword, series_id in INGREDIENT_SERIES:
        if keyword == "egg":
            if re.search(r"\beggs?\b", lower_name):
                return series_id
        elif keyword in lower_name:
            return series_id
    return None


def parse_measure(measure):
    """Parse the first amount from common recipe measures.

    For ranges such as '2-3 tbsp', use the midpoint. Return (amount, unit).
    Unrecognized or missing quantities are deliberately not guessed.
    """
    if not measure:
        return None, ""

    text = measure.lower().strip().replace("½", "1/2").replace("¼", "1/4").replace("¾", "3/4")
    text = text.replace(",", ".")
    number_pattern = r"(?:\d+\s+\d+/\d+|\d+/\d+|\d+(?:\.\d+)?)"
    range_match = re.search(rf"({number_pattern})\s*[-–]\s*({number_pattern})", text)

    def to_number(value):
        value = value.strip()
        if " " in value and "/" in value:
            whole, fraction = value.split(None, 1)
            return float(whole) + float(Fraction(fraction))
        if "/" in value:
            return float(Fraction(value))
        return float(value)

    try:
        if range_match:
            amount = (to_number(range_match.group(1)) + to_number(range_match.group(2))) / 2
            unit_text = text[range_match.end():].strip()
        else:
            match = re.search(number_pattern, text)
            if not match:
                return None, ""
            amount = to_number(match.group(0))
            unit_text = text[match.end():].strip()
    except (ValueError, ZeroDivisionError):
        return None, ""

    unit_text = re.sub(r"^[\s,]+", "", unit_text)
    return amount, unit_text


def quantity_in_bls_unit(measure, ingredient_name, target_unit):
    """Convert recipe measures to the BLS retail unit when conversion is clear."""
    amount, unit_text = parse_measure(measure)
    if amount is None:
        return None

    unit_text = unit_text.lower()
    unit_text = re.sub(r"\b(of|the|about|approximately|approx\.?)\b", " ", unit_text)
    unit_text = re.sub(r"\s+", " ", unit_text).strip()

    if target_unit == "dozen":
        if not unit_text or "egg" in unit_text or "large" in unit_text:
            return amount / 12
        if "dozen" in unit_text:
            return amount
        return None

    if target_unit == "lb":
        conversions = {
            "g": 1 / 453.59237, "gram": 1 / 453.59237, "grams": 1 / 453.59237,
            "kg": 2.20462262, "kilogram": 2.20462262, "kilograms": 2.20462262,
            "oz": 1 / 16, "ounce": 1 / 16, "ounces": 1 / 16,
            "lb": 1, "lbs": 1, "pound": 1, "pounds": 1,
        }
        for unit, factor in conversions.items():
            if re.search(rf"\b{re.escape(unit)}\b", unit_text):
                return amount * factor
        return None

    if target_unit == "gallon":
        return convert_volume_to_fl_oz(amount, unit_text) / 128 if convert_volume_to_fl_oz(amount, unit_text) is not None else None

    return None


def convert_volume_to_fl_oz(amount, unit_text):
    """Convert a clearly stated liquid measure to U.S. fluid ounces."""
    conversions = {
        "ml": 1 / 29.5735295625, "milliliter": 1 / 29.5735295625,
        "milliliters": 1 / 29.5735295625, "l": 1000 / 29.5735295625,
        "liter": 1000 / 29.5735295625, "liters": 1000 / 29.5735295625,
        "fl oz": 1, "fluid ounce": 1, "fluid ounces": 1,
        "cup": 8, "cups": 8, "tbsp": 0.5, "tablespoon": 0.5, "tablespoons": 0.5,
        "tsp": 1 / 6, "teaspoon": 1 / 6, "teaspoons": 1 / 6,
        "pint": 16, "pints": 16, "quart": 32, "quarts": 32,
        "gallon": 128, "gallons": 128,
    }
    # Match longer units first so "fl oz" is not mistaken for "oz".
    for unit in sorted(conversions, key=len, reverse=True):
        if re.search(rf"(?<![a-z]){re.escape(unit)}(?![a-z])", unit_text):
            return amount * conversions[unit]
    return None


def convert_supplemental_quantity(measure, price_unit):
    """Convert recipe measures to the unit used by supplemental grocery data.

    No density-based volume/weight conversions are guessed. For example, cups of
    flour cannot be converted to ounces without a reliable ingredient-specific density.
    """
    amount, unit_text = parse_measure(measure)
    if amount is None:
        return None
    unit_text = unit_text.lower().strip()
    unit_text = re.sub(r"\b(of|the|about|approximately|approx\.?)\b", " ", unit_text)
    unit_text = re.sub(r"\s+", " ", unit_text).strip()
    target = (price_unit or "").lower().strip()

    if target in ("per lb", "per pound"):
        factors = {"g": 1/453.59237, "gram": 1/453.59237, "grams": 1/453.59237,
                   "kg": 2.20462262, "kilogram": 2.20462262, "kilograms": 2.20462262,
                   "oz": 1/16, "ounce": 1/16, "ounces": 1/16,
                   "lb": 1, "lbs": 1, "pound": 1, "pounds": 1}
        for unit in sorted(factors, key=len, reverse=True):
            if re.search(rf"(?<![a-z]){re.escape(unit)}(?![a-z])", unit_text):
                return amount * factors[unit]
        return None

    if target in ("per oz", "per ounce"):
        factors = {"g": 1/28.349523125, "gram": 1/28.349523125, "grams": 1/28.349523125,
                   "kg": 1000/28.349523125, "kilogram": 1000/28.349523125,
                   "oz": 1, "ounce": 1, "ounces": 1, "lb": 16, "lbs": 16,
                   "pound": 16, "pounds": 16}
        for unit in sorted(factors, key=len, reverse=True):
            if re.search(rf"(?<![a-z]){re.escape(unit)}(?![a-z])", unit_text):
                return amount * factors[unit]
        return None

    if target in ("per fl oz", "per fluid ounce"):
        return convert_volume_to_fl_oz(amount, unit_text)

    if target in ("per liter", "per litre"):
        fl_oz = convert_volume_to_fl_oz(amount, unit_text)
        return fl_oz / 33.8140227 if fl_oz is not None else None

    if target in ("per gallon",):
        fl_oz = convert_volume_to_fl_oz(amount, unit_text)
        return fl_oz / 128 if fl_oz is not None else None

    if target in ("per each", "each", "per item"):
        # A bare number in TheMealDB commonly means a count (e.g. "2").
        if not unit_text or any(word in unit_text for word in ("each", "whole", "piece", "pieces", "clove", "cloves", "lemon", "lime", "avocado", "pepper", "tortilla")):
            return amount
        return None

    if target in ("per dozen", "dozen"):
        if not unit_text or "egg" in unit_text:
            return amount / 12
        if "dozen" in unit_text:
            return amount
    return None


# Supplemental ingredient names and safe aliases. More specific names are checked first.
GEMINI_ALIASES = {
    "red onions": ["red onion"],
    "onions": ["onion"],
    "carrots": ["carrot"],
    "lemons": ["lemon"],
    "avocados": ["avocado"],
    "mushrooms": ["mushroom"],
    "bell peppers": ["bell pepper", "capsicum"],
    "canned tomatoes": ["canned tomato", "diced tomatoes", "crushed tomatoes"],
    "tomato paste": ["tomato puree", "tomato purée", "tomato paste"],
    "olive oil": ["extra virgin olive oil", "olive oil"],
    "vegetable oil": ["canola oil", "vegetable oil"],
    "beans": ["black beans", "kidney beans", "cannellini beans", "white beans"],
    "chickpeas": ["chickpea", "garbanzo", "garbanzo beans"],
    "mozzarella cheese": ["mozzarella"],
    "parmesan cheese": ["parmesan"],
    "cream cheese": ["cream cheese"],
    "ground turkey": ["ground turkey", "minced turkey"],
    "heavy cream": ["heavy cream", "whipping cream"],
    "flour tortillas": ["flour tortilla", "tortilla"],
    "dried oregano": ["oregano"],
}


def normalize_ingredient(value):
    value = (value or "").lower().replace("&", " and ")
    value = re.sub(r"[^a-z0-9 ]", " ", value)
    return re.sub(r"\s+", " ", value).strip()


def find_supplemental_record(ingredient_name, supplemental):
    name = normalize_ingredient(ingredient_name)
    prices = supplemental.get("prices", {})
    candidates = []
    for key in prices:
        aliases = GEMINI_ALIASES.get(key, [])
        candidates.append((key, [key] + aliases))
    # Longest match first avoids matching "onions" before "red onions".
    candidates.sort(key=lambda item: max(len(alias) for alias in item[1]), reverse=True)
    for key, aliases in candidates:
        for alias in aliases:
            normalized_alias = normalize_ingredient(alias)
            if normalized_alias and re.search(rf"\b{re.escape(normalized_alias)}\b", name):
                return key, prices[key]
    return None, None


def load_supplemental_prices():
    data = load_json(GEMINI_PRICE_FILE, {"updated_month": None, "source": "Gemini-assisted web research", "prices": {}})
    if not isinstance(data, dict) or not isinstance(data.get("prices"), dict):
        return {"updated_month": None, "source": "Gemini-assisted web research", "prices": {}}
    return data


def calculate_record_cost(measure, price_record, supplemental=False):
    """Calculate a cost only when the recipe quantity matches a known price unit."""
    if supplemental:
        quantity = convert_supplemental_quantity(measure, price_record.get("unit", ""))
    else:
        bls_unit = (price_record.get("unit", "") or "").lower().replace("per ", "", 1)
        quantity = quantity_in_bls_unit(measure, "", bls_unit)
    try:
        price = float(price_record.get("price"))
    except (TypeError, ValueError):
        return None
    if quantity is None or price < 0:
        return None
    return round(price * quantity, 2)


def ingredient_price(ingredient_name, measure, bls_cache=None, supplemental=None):
    """Use BLS first; use supplemental Gemini research only if BLS cannot price it."""
    if bls_cache is None:
        bls_cache = load_price_cache()
    if supplemental is None:
        supplemental = load_supplemental_prices()

    series_id = find_bls_series(ingredient_name)
    if series_id:
        record = bls_cache.get("prices", {}).get(series_id)
        if record:
            cost = calculate_record_cost(measure, record, supplemental=False)
            if cost is not None:
                return {
                    "cost": cost, "price_item": record.get("item_name"),
                    "price_period": record.get("period"), "price_source": "BLS",
                    "price_source_detail": "BLS U.S. city average",
                    "price_url": None, "price_location": "U.S. city average"
                }

    key, record = find_supplemental_record(ingredient_name, supplemental)
    if record:
        cost = calculate_record_cost(measure, record, supplemental=True)
        if cost is not None:
            return {
                "cost": cost, "price_item": record.get("item_name", key),
                "price_period": record.get("research_date", supplemental.get("updated_month")),
                "price_source": "Supplemental", "price_source_detail": record.get("source", "Supplemental grocery research"),
                "price_url": record.get("source_url"), "price_location": record.get("location")
            }

    return {
        "cost": None, "price_item": None, "price_period": None,
        "price_source": None, "price_source_detail": None,
        "price_url": None, "price_location": None
    }


def ingredient_list(meal):
    ingredients = []
    for i in range(1, 21):
        name = (meal.get(f"strIngredient{i}") or "").strip()
        if name:
            ingredients.append((name, (meal.get(f"strMeasure{i}") or "").strip()))

    needed_series = {
        series_id for name, _ in ingredients
        if (series_id := find_bls_series(name)) is not None
    }
    cache = refresh_bls_prices(needed_series)
    supplemental = load_supplemental_prices()

    items = []
    for ingredient, measure in ingredients:
        pricing = ingredient_price(ingredient, measure, cache, supplemental)
        items.append({"name": ingredient, "measure": measure, **pricing})
    return items


def meal_cost(meal):
    """Sum priced ingredients; unpriced ingredients are excluded, not guessed."""
    costs = [item["cost"] for item in ingredient_list(meal) if item["cost"] is not None]
    return round(sum(costs), 2) if costs else None

def favorite_ids():
    data = load_json(FAVORITES_FILE, {"meal_ids": []})
    return data.get("meal_ids", [])


# Recipes and their costs rarely change, so keep them in memory while the app runs.
# This keeps the calendar (which can show a whole month of meals) from re-fetching every meal.
_meal_cache = {}
_cost_cache = {}
_recommended_cache = {}


def get_meal(meal_id):
    meal_id = str(meal_id)
    if meal_id in _meal_cache:
        return _meal_cache[meal_id]
    response = requests.get(f"{MEALDB_API}/lookup.php", params={"i": meal_id}, timeout=12)
    response.raise_for_status()
    meals = response.json().get("meals") or []
    meal = meals[0] if meals else None
    if meal:
        _meal_cache[meal_id] = meal
    return meal


def get_meals(meal_ids):
    """Look up several meals at once. Returns {meal_id: meal}, skipping any that fail to load."""
    ids = list(dict.fromkeys(str(meal_id) for meal_id in meal_ids))

    def safe_lookup(meal_id):
        try:
            return meal_id, get_meal(meal_id)
        except requests.RequestException:
            return meal_id, None

    with ThreadPoolExecutor(max_workers=8) as pool:
        return {meal_id: meal for meal_id, meal in pool.map(safe_lookup, ids) if meal}


def cost_for(meal):
    """meal_cost() with the result remembered per meal ID."""
    meal_id = meal["idMeal"]
    if meal_id not in _cost_cache:
        _cost_cache[meal_id] = meal_cost(meal)
    return _cost_cache[meal_id]


def parse_price(value):
    """'' means no limit. Raises ValueError for text that isn't a number."""
    value = (value or "").strip()
    return float(value) if value else None


def filter_by_cost(meals, costs, max_cost):
    """Keep meals that cost max_cost or less. With no limit, every meal is kept;
    with a limit, meals that could not be priced are left out."""
    if max_cost is None:
        return meals
    return [
        meal for meal in meals
        if costs.get(meal["idMeal"]) is not None
        and costs[meal["idMeal"]] <= max_cost
    ]


RECOMMEND_LETTERS = "abcdefghijklmnoprstvwy"


def recommended_meals():
    """Recipes for 'Recommended Recipes': one TheMealDB first-letter search that rotates daily."""
    today_key = date.today().isoformat()
    if today_key in _recommended_cache:
        return _recommended_cache[today_key]
    rng = random.Random(today_key)
    letters = list(RECOMMEND_LETTERS)
    rng.shuffle(letters)
    for letter in letters[:3]:
        response = requests.get(f"{MEALDB_API}/search.php", params={"f": letter}, timeout=12)
        response.raise_for_status()
        meals = response.json().get("meals") or []
        if meals:
            rng.shuffle(meals)
            for meal in meals:
                _meal_cache.setdefault(meal["idMeal"], meal)
            _recommended_cache.clear()
            _recommended_cache[today_key] = meals
            return meals
    return []


def instruction_steps(text):
    """Split TheMealDB instructions into steps by line, dropping bare 'STEP 1' style labels
    and leading step numbers (the page numbers the steps itself)."""
    steps = []
    for line in (text or "").splitlines():
        line = line.strip()
        if not line or re.fullmatch(r"(step\s*)?\d+[.:)]?", line, re.IGNORECASE):
            continue
        line = re.sub(r"^(step\s*\d+\s*[.:)\-–]?\s*|\d+[.)]\s+)", "", line, flags=re.IGNORECASE)
        if line:
            steps.append(line)
    return steps


@app.route("/")
def index():
    # Old search links (/?q=...) now live on /search
    if request.args.get("q"):
        return redirect(url_for("search", **request.args.to_dict()))

    today = date.today()
    today_ids = load_plan().get(today.isoformat(), [])
    meals_by_id = get_meals(today_ids)
    today_meals = [meals_by_id[meal_id] for meal_id in today_ids if meal_id in meals_by_id]

    recommended = []
    try:
        recommended = recommended_meals()[:4]
    except (requests.RequestException, ValueError):
        flash("Could not load recipes right now. Please try again.", "error")

    costs = {meal["idMeal"]: cost_for(meal) for meal in today_meals + recommended}
    priced = [costs[meal["idMeal"]] for meal in today_meals if costs[meal["idMeal"]] is not None]
    return render_template(
        "home.html", today=today, today_meals=today_meals, today_total=round(sum(priced), 2),
        recommended=recommended, costs=costs, favorites=favorite_ids()
    )


@app.route("/search")
def search():
    query = request.args.get("q", "").strip()
    max_cost = request.args.get("max_cost", "").strip()
    meals, costs = [], {}
    try:
        if query:
            response = requests.get(f"{MEALDB_API}/search.php", params={"s": query}, timeout=12)
            response.raise_for_status()
            meals = response.json().get("meals") or []
            for meal in meals:
                _meal_cache.setdefault(meal["idMeal"], meal)
        else:
            # "View more" from the home page: the full recommended list
            meals = recommended_meals()[:24]
        for meal in meals:
            costs[meal["idMeal"]] = cost_for(meal)
        meals = filter_by_cost(meals, costs, parse_price(max_cost))
    except (requests.RequestException, ValueError):
        flash("Could not load recipes right now. Please try again.", "error")
    return render_template(
        "search.html", query=query, max_cost=max_cost, meals=meals,
        costs=costs, favorites=favorite_ids()
    )


@app.route("/meal/<meal_id>")
def details(meal_id):
    try:
        meal = get_meal(meal_id)
        if not meal:
            flash("Recipe not found.", "error")
            return redirect(url_for("index"))
        items = ingredient_list(meal)
        priced_total = round(sum(item["cost"] for item in items if item["cost"] is not None), 2)
        priced_count = sum(1 for item in items if item["cost"] is not None)
        return render_template(
            "detail.html", meal=meal, ingredients=items, total=priced_total,
            priced_count=priced_count, ingredient_count=len(items), favorites=favorite_ids(),
            steps=instruction_steps(meal.get("strInstructions")), today=date.today(),
            planned_dates=sorted(key for key, ids in load_plan().items() if meal_id in ids)
        )
    except requests.RequestException:
        flash("Could not retrieve recipe details. Try again.", "error")
        return redirect(url_for("index"))


@app.route("/favorite/<meal_id>", methods=["POST"])
def toggle_favorite(meal_id):
    data = load_json(FAVORITES_FILE, {"meal_ids": []})
    ids = data.setdefault("meal_ids", [])
    if meal_id in ids:
        ids.remove(meal_id)
    else:
        ids.append(meal_id)
    save_json(FAVORITES_FILE, data)
    # Save buttons call this in the background (no page reload) and get the new state back
    if request.accept_mimetypes.best == "application/json":
        return jsonify(saved=meal_id in ids)
    return redirect(request.referrer or url_for("index"))


@app.route("/profile")
def profile():
    """Placeholder profile page (no accounts yet)."""
    return render_template("profile.html")


@app.route("/saved")
def saved():
    ids = favorite_ids()
    meals, costs = [], {}
    for meal_id in ids:
        try:
            meal = get_meal(meal_id)
            if meal:
                meals.append(meal)
                costs[meal_id] = cost_for(meal)
        except requests.RequestException:
            pass
    query = request.args.get("q", "").lower()
    if query:
        meals = [meal for meal in meals if query in meal.get("strMeal", "").lower()]
    return render_template("saved.html", meals=meals, costs=costs, favorites=ids, query=query)


WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def week_start(day):
    """Monday of the week containing `day`."""
    return day - timedelta(days=day.weekday())


def parse_date(value, default=None):
    try:
        return date.fromisoformat(value or "")
    except (TypeError, ValueError):
        return default


def load_plan():
    """Meal plan keyed by real date: {"2026-12-01": ["52772", ...]}; list order = order in the day.
    A plan saved in the old weekday format ({"Monday": [...]}) is moved onto this week's dates."""
    data = load_json(PLAN_FILE, {})
    if not isinstance(data, dict):
        data = {}
    if any(key in WEEKDAYS for key in data):
        monday = week_start(date.today())
        migrated = {}
        for key, ids in data.items():
            if key in WEEKDAYS:
                if ids:
                    migrated[(monday + timedelta(days=WEEKDAYS.index(key))).isoformat()] = list(ids)
            else:
                migrated[key] = ids
        data = migrated
        save_plan(data)
    return data


def save_plan(data):
    save_json(PLAN_FILE, {key: ids for key, ids in sorted(data.items()) if ids})


@app.route("/plan", methods=["GET", "POST"])
def plan():
    plan_data = load_plan()
    if request.method == "POST":
        # Add a meal to one or more dates (recipe page calendar, or the month view "+" picker)
        days = [day for day in (parse_date(value) for value in request.form.getlist("date")) if day]
        meal_id = request.form.get("meal_id")
        added = []
        if days and meal_id:
            for day in days:
                ids = plan_data.setdefault(day.isoformat(), [])
                if meal_id not in ids:
                    ids.append(meal_id)
                    added.append(day.isoformat())
            save_plan(plan_data)
        # The recipe page adds in the background and stays on the page
        if request.accept_mimetypes.best == "application/json":
            return jsonify(ok=bool(days and meal_id), added=added)
        view = "month" if request.form.get("view") == "month" else "week"
        return redirect(url_for("plan", view=view, date=(days[0] if days else date.today()).isoformat()))

    today = date.today()
    view = "month" if request.args.get("view") == "month" else "week"
    anchor = parse_date(request.args.get("date"), today)

    if view == "week":
        start = week_start(anchor)
        end = start + timedelta(days=6)
        dates = [start + timedelta(days=i) for i in range(7)]
        prev_date, next_date = start - timedelta(days=7), start + timedelta(days=7)
        start_text = f"{start:%b} {start.day}" + (f", {start.year}" if start.year != end.year else "")
        label = f"{start_text} – {end:%b} {end.day}, {end.year}"
    else:
        first = anchor.replace(day=1)
        days_in_month = calendar.monthrange(first.year, first.month)[1]
        rows = math.ceil((first.weekday() + days_in_month) / 7)
        start = week_start(first)
        dates = [start + timedelta(days=i) for i in range(rows * 7)]
        prev_date = (first - timedelta(days=1)).replace(day=1)
        next_date = (first + timedelta(days=32)).replace(day=1)
        label = f"{first:%B %Y}"

    saved_ids = favorite_ids()
    planned_ids = [meal_id for day in dates for meal_id in plan_data.get(day.isoformat(), [])]
    meals_by_id = get_meals(planned_ids + saved_ids)
    costs = {meal_id: cost_for(meal) for meal_id, meal in meals_by_id.items()}

    days = []
    for day in dates:
        meals = [meals_by_id[meal_id] for meal_id in plan_data.get(day.isoformat(), []) if meal_id in meals_by_id]
        priced = [costs[meal["idMeal"]] for meal in meals if costs[meal["idMeal"]] is not None]
        days.append({
            "date": day, "key": day.isoformat(), "meals": meals,
            "total": round(sum(priced), 2) if priced else None,
            "in_month": view == "week" or day.month == anchor.month,
        })

    return render_template(
        "plan.html", view=view, anchor=anchor, label=label, days=days, today=today,
        prev_date=prev_date, next_date=next_date, costs=costs,
        saved=[meals_by_id[meal_id] for meal_id in saved_ids if meal_id in meals_by_id]
    )


@app.route("/plan/remove", methods=["POST"])
def remove_from_plan():
    key = request.form.get("date", "")
    meal_id = request.form.get("meal_id")
    data = load_plan()
    if meal_id in data.get(key, []):
        data[key].remove(meal_id)
        save_plan(data)
    return redirect(request.referrer or url_for("plan"))


@app.route("/plan/move", methods=["POST"])
def move_in_plan():
    """Calendar drag & drop. JSON body: {"meal_id", "from": date or null, "to": date or null, "index"}.
    from = null adds a saved recipe; to = null removes the meal from the plan;
    index = position in the target day (left out = end of the day)."""
    body = request.get_json(silent=True) or {}
    meal_id = str(body.get("meal_id") or "")
    source = parse_date(body.get("from"))
    target = parse_date(body.get("to"))
    if not meal_id or (source is None and target is None):
        return jsonify(ok=False), 400

    data = load_plan()
    # A meal can only be on a given day once
    if target and source != target and meal_id in data.get(target.isoformat(), []):
        return jsonify(ok=False), 409
    if source:
        ids = data.get(source.isoformat(), [])
        if meal_id not in ids:
            return jsonify(ok=False), 404
        ids.remove(meal_id)
    if target:
        ids = data.setdefault(target.isoformat(), [])
        index = body.get("index")
        if not isinstance(index, int) or not 0 <= index <= len(ids):
            index = len(ids)
        ids.insert(index, meal_id)
    save_plan(data)
    return jsonify(ok=True)


if __name__ == "__main__":
    app.run(debug=True)
