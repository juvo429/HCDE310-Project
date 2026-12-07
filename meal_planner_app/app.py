from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, session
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
# Favorites and the meal plan live in each visitor's signed session cookie (no server storage),
# so keep the cookie for a year instead of losing it when the browser closes.
app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(days=365)

DATA_DIR = os.path.dirname(os.path.abspath(__file__))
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
            _price_cache = cache
            try:
                save_json(PRICE_FILE, cache)
            except OSError:
                # Read-only file systems (e.g. Vercel): keep the new prices in memory only.
                pass
    except (requests.RequestException, ValueError, KeyError, TypeError):
        # Keep older cached values and let the rest of the app continue working.
        return cache

    return cache


def find_bls_series(ingredient_name):
    lower_name = ingredient_name.lower()
    # Do not mistake eggplant for eggs or stocks/broths for whole chicken.
    if any(term in lower_name for term in ("stock", "broth", "starch")):
        return None
    # These BLS series describe specific forms of the food, not all variations
    # (e.g. rice vinegar is not rice, potato starch is not potatoes, coconut milk is not milk).
    if "rice" in lower_name and any(term in lower_name for term in ("brown", "sushi", "short grain", "noodle", "rice paper", "vinegar", "flour", "wine")):
        return None
    if "milk" in lower_name and any(term in lower_name for term in ("skim", "nonfat", "low fat", "2%", "2 percent", "coconut", "almond", "oat", "soy", "condensed", "evaporated", "buttermilk")):
        return None
    if "tomato" in lower_name and any(term in lower_name for term in ("canned", "paste", "puree", "sauce", "ketchup", "dried", "juice")):
        return None
    if "sugar" in lower_name and any(term in lower_name for term in ("brown", "syrup", "vanilla")):
        return None
    if "flour" in lower_name and any(term in lower_name for term in ("corn", "rice", "buckwheat", "chickpea", "almond", "coconut")):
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
    # "Juice of one", "two sliced"
    for word, digit in (("one", "1"), ("two", "2"), ("three", "3"), ("four", "4"), ("five", "5"), ("six", "6")):
        text = re.sub(rf"\b{word}\b", digit, text)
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
                # "Pinch" / "a dash" / "Knob" with no number means one of them
                if re.match(r"(a\s+)?(pinch|dash|knob)\b", text):
                    return 1.0, text
                return None, ""
            amount = to_number(match.group(0))
            unit_text = text[match.end():].strip()
    except (ValueError, ZeroDivisionError):
        return None, ""

    unit_text = re.sub(r"^[\s,]+", "", unit_text)
    return amount, unit_text


# Recipe measures are converted to a base amount: grams (weight), U.S. fluid ounces
# (volume) or items (count), then to the unit the price is quoted in.
WEIGHT_UNITS_G = {
    "g": 1, "gram": 1, "grams": 1, "kg": 1000, "kilogram": 1000, "kilograms": 1000,
    "oz": 28.349523125, "ounce": 28.349523125, "ounces": 28.349523125,
    "lb": 453.59237, "lbs": 453.59237, "pound": 453.59237, "pounds": 453.59237,
}
_ML = 1 / 29.5735295625
VOLUME_UNITS_FL_OZ = {
    "ml": _ML, "milliliter": _ML, "milliliters": _ML, "millilitre": _ML, "millilitres": _ML,
    "l": 1000 * _ML, "liter": 1000 * _ML, "liters": 1000 * _ML, "litre": 1000 * _ML, "litres": 1000 * _ML,
    "fl oz": 1, "fluid ounce": 1, "fluid ounces": 1,
    "cup": 8, "cups": 8, "pint": 16, "pints": 16, "quart": 32, "quarts": 32,
    "gallon": 128, "gallons": 128,
    "tbsp": 0.5, "tbsps": 0.5, "tbs": 0.5, "tbls": 0.5, "tblsp": 0.5, "tbl": 0.5,
    "tablespoon": 0.5, "tablespoons": 0.5,
    "tsp": 1 / 6, "tsps": 1 / 6, "teaspoon": 1 / 6, "teaspoons": 1 / 6,
    "knob": 0.5,  # a knob (of butter) is about a tablespoon
    "dash": 1 / 48, "pinch": 1 / 96,
}
# Price units ("per lb", "per each", ...) -> (kind, size of one price unit in base units).
PRICE_UNITS = {
    "lb": ("weight", 453.59237), "pound": ("weight", 453.59237),
    "oz": ("weight", 28.349523125), "ounce": ("weight", 28.349523125),
    "fl oz": ("volume", 1), "fluid ounce": ("volume", 1),
    "gallon": ("volume", 128), "liter": ("volume", 1000 * _ML), "litre": ("volume", 1000 * _ML),
    "each": ("count", 1), "item": ("count", 1), "dozen": ("count", 12),
}
# Words that mean the amount is not a countable number of items.
VAGUE_MEASURE_WORDS = (
    "handful", "sprig", "splash", "drizzle", "can", "tin", "packet", "pack", "jar",
    "bottle", "cube", "bag", "box", "garnish", "serve", "taste", "sprinkl",
)
SIZE_FACTORS = {"large": 1.3, "big": 1.3, "small": 0.7}

# Approximate kitchen conversions (common USDA / baking-reference figures), used only when the
# recipe and the price use different kinds of unit, e.g. "1 tsp" of salt priced per oz.
#   cup_g: grams in one U.S. cup        each_g: grams in one item ("2 onions")
#   stick_g: grams in one stick         fl_oz_per_each: juice or chopped volume from one priced item
#   parts_per_each: parts in one priced item, for counts of parts (garlic cloves per bulb,
#                   stalks per bunch of celery or green onions)
INGREDIENT_FACTS = {
    "garlic powder": {"cup_g": 150},
    "garlic": {"parts_per_each": 10, "fl_oz_per_each": 1.67},  # ~10 cloves; 1 minced clove ~ 1 tsp
    "green onion": {"parts_per_each": 7, "fl_oz_per_each": 8},
    "spring onion": {"parts_per_each": 7, "fl_oz_per_each": 8},
    "scallion": {"parts_per_each": 7, "fl_oz_per_each": 8},
    "ginger": {"cup_g": 96, "each_g": 30},  # grated; a "piece" is about a thumb
    "greek yogurt": {"cup_g": 245},
    "yogurt": {"cup_g": 245},
    "honey": {"cup_g": 340},
    "brown sugar": {"cup_g": 220},
    "chili powder": {"cup_g": 120},
    "chilli powder": {"cup_g": 120},
    "garam masala": {"cup_g": 100},
    "cumin": {"cup_g": 100},
    "turmeric": {"cup_g": 145},
    "allspice": {"cup_g": 95},
    "yeast": {"cup_g": 136},
    "olives": {"cup_g": 135, "each_g": 4},
    "condensed milk": {"cup_g": 306},
    "jersey royal potato": {"each_g": 40},
    "new potato": {"each_g": 50},
    "baby potato": {"each_g": 40},
    "potato": {"each_g": 213},
    "shallot": {"each_g": 40},
    "radish": {"each_g": 9},
    "chilli": {"each_g": 15},
    "chili": {"each_g": 15},
    "jalapeno": {"each_g": 15},
    "lettuce": {"each_g": 500},
    "lime": {"fl_oz_per_each": 1.0},  # juice
    "feta": {"cup_g": 150},
    "peanut butter": {"cup_g": 258},
    "peanut": {"cup_g": 146},
    "quinoa": {"cup_g": 170},
    "sour cream": {"cup_g": 230},
    "sesame seed": {"cup_g": 144},
    "bean sprout": {"cup_g": 104},
    "parsley": {"fl_oz_per_each": 8},  # one bunch gives about 1 cup chopped
    "kosher salt": {"cup_g": 145},
    "salt": {"cup_g": 288},
    "paprika": {"cup_g": 110},
    "black pepper": {"cup_g": 110},
    "cinnamon": {"cup_g": 125},
    "cornstarch": {"cup_g": 128},
    "corn starch": {"cup_g": 128},
    "cornflour": {"cup_g": 128},
    "corn flour": {"cup_g": 128},
    "baking powder": {"cup_g": 220},
    "oregano": {"cup_g": 48},
    "mustard": {"cup_g": 250},
    "tomato paste": {"cup_g": 260},
    "tomato puree": {"cup_g": 260},
    "ketchup": {"cup_g": 270},
    "butter": {"cup_g": 227, "stick_g": 113},
    "icing sugar": {"cup_g": 120},
    "powdered sugar": {"cup_g": 120},
    "sugar": {"cup_g": 200},
    "flour": {"cup_g": 125},
    "rice": {"cup_g": 185},
    "lentil": {"cup_g": 190},
    "chickpea": {"cup_g": 165},
    "bean": {"cup_g": 170},
    "parmesan": {"cup_g": 100},
    "mozzarella": {"cup_g": 113},
    "cheddar": {"cup_g": 113},
    "cream cheese": {"cup_g": 232},
    "spinach": {"cup_g": 30},
    "mushroom": {"cup_g": 70, "each_g": 18},
    "onion": {"cup_g": 160, "each_g": 150},
    "carrot": {"cup_g": 128, "each_g": 60},
    "tomato": {"cup_g": 180, "each_g": 125},
    "banana": {"cup_g": 150, "each_g": 120},
    "egg": {"each_g": 50},
    "chicken thigh": {"each_g": 150},
    "chicken leg": {"each_g": 300},
    "chicken drumstick": {"each_g": 110},
    "chicken breast": {"each_g": 225},
    "chicken": {"each_g": 1600},  # a whole bird
    "bacon": {"each_g": 28},  # one slice
    "pork chop": {"each_g": 200},
    "bread": {"each_g": 28},  # one slice
    "lemon": {"fl_oz_per_each": 1.5},  # juice
    "celery": {"parts_per_each": 9},
}
WHOLE_ITEM_WORDS = ("bulb", "head", "bunch", "whole")


def ingredient_facts(ingredient_name):
    """Conversion facts for the most specific matching name ("chicken thigh" before "chicken")."""
    name = normalize_ingredient(ingredient_name)
    for phrase in sorted(INGREDIENT_FACTS, key=len, reverse=True):
        if re.search(rf"\b{re.escape(phrase)}(?:s|es)?\b", name):
            return INGREDIENT_FACTS[phrase]
    return {}


def match_unit(unit_text):
    """Return ("weight", grams) or ("volume", fl oz) for the longest unit named in the text."""
    best = None
    for kind, table in (("weight", WEIGHT_UNITS_G), ("volume", VOLUME_UNITS_FL_OZ)):
        for unit, factor in table.items():
            if re.search(rf"(?<![a-z]){re.escape(unit)}(?![a-z])", unit_text):
                if best is None or len(unit) > best[0]:
                    best = (len(unit), kind, factor)
    return (best[1], best[2]) if best else (None, None)


def quantity_in_price_unit(measure, ingredient_name, price_unit):
    """How many price units (lb, oz, fl oz, each, dozen, ...) a recipe measure uses.

    Same-kind conversions (grams to lb, tbsp to fl oz) are exact. Cross-kind conversions
    (tsp of salt to oz, "2 onions" to lb) use the approximate INGREDIENT_FACTS and are
    skipped when no fact is known. Returns None when the amount can't be worked out.
    """
    amount, unit_text = parse_measure(measure)
    if amount is None:
        return None
    unit_text = re.sub(r"\b(of|the|about|approximately|approx\.?)\b", " ", unit_text.lower())
    unit_text = re.sub(r"\s+", " ", unit_text).strip()

    target = re.sub(r"^per\s+", "", (price_unit or "").lower().strip())
    if target not in PRICE_UNITS:
        return None
    target_kind, target_size = PRICE_UNITS[target]
    facts = ingredient_facts(ingredient_name)

    kind, factor = match_unit(unit_text)
    if kind:
        base = amount * factor
    elif re.search(r"\b(sticks?|stalks?|ribs?)\b", unit_text) and "stick_g" in facts:
        kind, base = "weight", amount * facts["stick_g"]
    elif any(word in unit_text for word in VAGUE_MEASURE_WORDS):
        return None
    elif "parts_per_each" in facts and not any(word in unit_text for word in WHOLE_ITEM_WORDS):
        # "2 cloves" of garlic or "2 sticks" of celery: parts of one priced bulb or bunch
        kind, base = "count", amount / facts["parts_per_each"]
    else:
        # A bare number, or one with descriptions ("2 chopped", "1 large"), is a count of items.
        kind, base = "count", amount

    if kind != target_kind:
        if kind == "volume" and target_kind == "weight" and "cup_g" in facts:
            base = base / 8 * facts["cup_g"]
        elif kind == "count" and target_kind == "weight" and "each_g" in facts:
            size = next((f for word, f in SIZE_FACTORS.items() if word in unit_text), 1)
            base = base * facts["each_g"] * size
        elif kind == "weight" and target_kind == "count" and "each_g" in facts:
            base = base / facts["each_g"]
        elif kind == "volume" and target_kind == "count" and "fl_oz_per_each" in facts:
            base = base / facts["fl_oz_per_each"]
        elif kind == "weight" and target_kind == "volume":
            base = base * _ML  # liquids sold by volume: treat 1 g as 1 ml
        else:
            return None
    return base / target_size


# Supplemental ingredient names and safe aliases. More specific names are checked first.
GEMINI_ALIASES = {
    "red onions": ["red onion"],
    "onions": ["onion"],
    "carrots": ["carrot"],
    "lemons": ["lemon"],
    "avocados": ["avocado"],
    "mushrooms": ["mushroom"],
    "bell peppers": ["bell pepper", "capsicum", "red pepper", "yellow pepper", "green pepper", "orange pepper"],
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
    "cornstarch": ["corn starch", "cornflour", "corn flour"],
    "garlic": ["garlic clove", "garlic cloves"],
    "chicken stock": ["chicken broth"],
    "ginger": ["fresh ginger", "ginger root"],
    "greek yogurt": ["greek yoghurt", "yogurt", "yoghurt", "plain yogurt", "natural yogurt"],
    "sesame oil": ["sesame seed oil", "toasted sesame oil"],
    "olives": ["black olives", "green olives", "kalamata olives", "pitted olives"],
    "brown sugar": ["light brown sugar", "dark brown sugar", "soft brown sugar"],
    "chili powder": ["chilli powder", "chile powder"],
    "rice vinegar": ["rice wine vinegar"],
    "green onions": ["green onion", "spring onion", "spring onions", "scallion", "scallions"],
    "ground cumin": ["cumin", "cumin powder", "cumin seeds"],
    "garlic powder": ["granulated garlic"],
    "turmeric": ["ground turmeric", "turmeric powder"],
    "allspice": ["ground allspice"],
    "yeast": ["active dry yeast", "dried yeast", "instant yeast", "fast action yeast"],
    "maple syrup": ["pure maple syrup"],
    "mangoes": ["mango", "mangos"],
    "sweetened condensed milk": ["condensed milk"],
    "cucumber": ["cucumbers"],
    "limes": ["lime"],
    "fresh chillies": ["red chilli", "green chilli", "red chili", "green chili", "chilli", "chillies",
                       "chili pepper", "chilli pepper", "jalapeno", "jalapenos"],
    "feta": ["feta cheese"],
    "fish sauce": [],
    "radishes": ["radish"],
    "rice noodles": ["rice noodle", "vermicelli rice noodles", "rice vermicelli", "rice stick noodles"],
    "lettuce": ["iceberg lettuce", "romaine lettuce", "little gem lettuce", "baby lettuce leaves"],
    "sesame seeds": ["sesame seed"],
    "peanut butter": ["smooth peanut butter", "crunchy peanut butter"],
    "peanuts": ["peanut", "roasted peanut", "roasted peanuts"],
    "shallots": ["shallot"],
    "parsley": ["fresh parsley", "flat leaf parsley", "flat-leaf parsley", "italian parsley", "curly parsley"],
    "arugula": ["rocket", "baby arugula", "wild rocket"],
}

# Generic names that only count when they are the whole ingredient name ("oil", not "coconut oil").
EXACT_ALIASES = {
    "oil": "vegetable oil",
    "cooking oil": "vegetable oil",
    "neutral oil": "vegetable oil",
    "pepper": "black pepper",
    "ground pepper": "black pepper",
}

# Names that contain a priced word but are a different product (peanut butter is not butter).
SUPPLEMENTAL_EXCLUSIONS = {
    "butter": ["peanut butter", "almond butter", "butter beans"],
    "onions": ["onion salt", "onion powder", "spring onion", "spring onions", "green onion", "green onions"],
    "celery": ["celery salt", "celery seed", "celery seeds"],
    "salt": ["onion salt", "celery salt", "garlic salt"],
    "mustard": ["mustard seed", "mustard seeds", "mustard powder"],
    "lemons": ["lemongrass", "lemon grass"],
    "beans": ["green beans"],
    "bell peppers": ["red pepper flakes", "roasted pepper", "roasted red pepper", "roasted peppers"],
    "garlic": ["garlic salt", "garlic paste"],
    "ginger": ["ground ginger", "ginger paste", "ginger cordial", "ginger ale", "ginger beer"],
    "greek yogurt": ["frozen yogurt"],
    "yeast": ["nutritional yeast"],
    "fresh chillies": ["chilli flakes", "chili flakes", "chilli sauce", "chili sauce", "chilli paste",
                       "chili paste", "chilli oil", "chili oil"],
    "peanuts": ["peanut oil", "peanut butter"],
    "limes": ["lime leaves", "lime leaf"],
    "parsley": ["parsley flakes", "dried parsley"],
}


def normalize_ingredient(value):
    value = (value or "").lower().replace("&", " and ")
    value = re.sub(r"[^a-z0-9 ]", " ", value)
    return re.sub(r"\s+", " ", value).strip()


def find_supplemental_record(ingredient_name, supplemental):
    name = normalize_ingredient(ingredient_name)
    prices = supplemental.get("prices", {})
    exact_key = EXACT_ALIASES.get(name)
    if exact_key in prices:
        return exact_key, prices[exact_key]
    candidates = [
        (normalize_ingredient(alias), key)
        for key in prices
        for alias in [key] + GEMINI_ALIASES.get(key, [])
    ]
    # Longest name first, across all entries, so "olive oil" wins over "oil"
    # and "red onions" over "onions".
    candidates.sort(key=lambda item: len(item[0]), reverse=True)
    for alias, key in candidates:
        if not alias or not re.search(rf"\b{re.escape(alias)}\b", name):
            continue
        if any(re.search(rf"\b{re.escape(normalize_ingredient(phrase))}\b", name)
               for phrase in SUPPLEMENTAL_EXCLUSIONS.get(key, [])):
            continue
        return key, prices[key]
    return None, None


def load_supplemental_prices():
    data = load_json(GEMINI_PRICE_FILE, {"updated_month": None, "source": "AI-assisted web research", "prices": {}})
    if not isinstance(data, dict) or not isinstance(data.get("prices"), dict):
        return {"updated_month": None, "source": "AI-assisted web research", "prices": {}}
    return data


def calculate_record_cost(measure, price_record, ingredient_name, priced_name=None):
    """Calculate a cost only when the recipe quantity can be converted to the price unit.
    priced_name (the matched price entry, e.g. "black pepper" for "pepper") is a second
    name to look up conversion facts under."""
    quantity = quantity_in_price_unit(measure, ingredient_name, price_record.get("unit", ""))
    if quantity is None and priced_name:
        quantity = quantity_in_price_unit(measure, priced_name, price_record.get("unit", ""))
    try:
        price = float(price_record.get("price"))
    except (TypeError, ValueError):
        return None
    if quantity is None or price < 0:
        return None
    return round(price * quantity, 2)


def ingredient_price(ingredient_name, measure, bls_cache=None, supplemental=None):
    """Use BLS first; use supplemental grocery research only if BLS cannot price it."""
    if bls_cache is None:
        bls_cache = load_price_cache()
    if supplemental is None:
        supplemental = load_supplemental_prices()

    if re.fullmatch(r"((cold|warm|hot|boiling|ice|tap|lukewarm)\s+)?water|ice( cubes?)?|crushed ice",
                    normalize_ingredient(ingredient_name)):
        return {
            "cost": 0.0, "price_item": None, "price_period": None, "price_source": "Free",
            "price_source_detail": None, "price_url": None, "price_location": None
        }

    series_id = find_bls_series(ingredient_name)
    if series_id:
        record = bls_cache.get("prices", {}).get(series_id)
        if record:
            cost = calculate_record_cost(measure, record, ingredient_name)
            if cost is not None:
                return {
                    "cost": cost, "price_item": record.get("item_name"),
                    "price_period": record.get("period"), "price_source": "BLS",
                    "price_source_detail": "BLS U.S. city average",
                    "price_url": None, "price_location": "U.S. city average"
                }

    key, record = find_supplemental_record(ingredient_name, supplemental)
    if record:
        cost = calculate_record_cost(measure, record, ingredient_name, key)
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
    return list(session.get("favorites", []))


def save_favorites(ids):
    session["favorites"] = ids
    session.permanent = True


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
    """Typed max price ("12", "$12.50", "12 dollars"): the first number in the text.
    Blank text, or text with no number in it, means no limit."""
    match = re.search(r"\d+(?:\.\d+)?|\.\d+", (value or "").replace(",", ""))
    return float(match.group(0)) if match else None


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


_catalog_cache = {}


def all_meals():
    """Every TheMealDB recipe, from its A-Z (and 0-9) first-letter lists, with full details.
    Name search (search.php?s=) stops at 25 results, so searching this list instead finds
    every match (e.g. 64 "chicken" recipes, not 25). Fetched once a day and remembered."""
    today_key = date.today().isoformat()
    if today_key not in _catalog_cache:
        def by_letter(letter):
            response = requests.get(f"{MEALDB_API}/search.php", params={"f": letter}, timeout=12)
            response.raise_for_status()
            return response.json().get("meals") or []

        with ThreadPoolExecutor(max_workers=8) as pool:
            batches = list(pool.map(by_letter, "abcdefghijklmnopqrstuvwxyz0123456789"))
        meals = list({meal["idMeal"]: meal for batch in batches for meal in batch}.values())
        for meal in meals:
            _meal_cache.setdefault(meal["idMeal"], meal)
        _catalog_cache.clear()
        _catalog_cache[today_key] = meals
    return _catalog_cache[today_key]


def search_meals(query):
    """Every recipe whose name contains the query. TheMealDB's own (max 25) results come
    first, then the rest of the matches from the full recipe list."""
    response = requests.get(f"{MEALDB_API}/search.php", params={"s": query}, timeout=12)
    response.raise_for_status()
    meals = response.json().get("meals") or []
    try:
        seen = {meal["idMeal"] for meal in meals}
        meals += sorted(
            (meal for meal in all_meals()
             if query.lower() in (meal.get("strMeal") or "").lower() and meal["idMeal"] not in seen),
            key=lambda meal: meal["strMeal"].lower(),
        )
    except (requests.RequestException, ValueError):
        pass   # full list unavailable: show TheMealDB's first 25
    for meal in meals:
        _meal_cache.setdefault(meal["idMeal"], meal)
    return meals


def area_of(meal):
    """A meal's cuisine, or "" when TheMealDB doesn't know it."""
    area = meal.get("strArea") or ""
    return "" if area == "Unknown" else area


def options_in(meals):
    """Meal types and cuisines that appear in these meals."""
    return {
        "categories": sorted({meal["strCategory"] for meal in meals if meal.get("strCategory")}),
        "areas": sorted({area_of(meal) for meal in meals} - {""}),
    }


def filter_menus(meals, category="", area=""):
    """Menu choices that each lead to at least one of these meals: the meal type menu lists
    types found among meals of the chosen cuisine, and the cuisine menu lists cuisines found
    among meals of the chosen type. A chosen value that matches nothing is still listed,
    so the menu shows it and it can be cleared."""
    categories = options_in(filter_meals(meals, area=area))["categories"]
    areas = options_in(filter_meals(meals, category=category))["areas"]
    if category and category not in categories:
        categories = sorted(categories + [category])
    if area and area not in areas:
        areas = sorted(areas + [area])
    return {"categories": categories, "areas": areas}


def filter_meals(meals, category="", area=""):
    """Keep meals of the chosen meal type and cuisine; a blank choice keeps everything."""
    return [
        meal for meal in meals
        if (not category or meal.get("strCategory") == category)
        and (not area or area_of(meal) == area)
    ]


def sort_by_cost(meals, costs, order):
    """order "price_asc" / "price_desc" sorts by estimated cost, unpriced meals last.
    Anything else keeps the original order."""
    if order not in ("price_asc", "price_desc"):
        return meals
    priced = [meal for meal in meals if costs.get(meal["idMeal"]) is not None]
    unpriced = [meal for meal in meals if costs.get(meal["idMeal"]) is None]
    priced.sort(key=lambda meal: costs[meal["idMeal"]], reverse=order == "price_desc")
    return priced + unpriced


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
    category = request.args.get("category", "").strip()
    area = request.args.get("area", "").strip()
    meals, costs = [], {}
    options = {"categories": [], "areas": []}
    try:
        if query:
            meals = search_meals(query)
        else:
            # "View more" from the home page: the full recommended list
            meals = recommended_meals()[:24]
        for meal in meals:
            costs[meal["idMeal"]] = cost_for(meal)
        meals = filter_by_cost(meals, costs, parse_price(max_cost))
        # The menus only offer choices found in these results, so no choice comes up empty
        options = filter_menus(meals, category, area)
        meals = filter_meals(meals, category, area)
    except (requests.RequestException, ValueError):
        flash("Could not load recipes right now. Please try again.", "error")
    return render_template(
        "search.html", query=query, max_cost=max_cost, meals=meals,
        costs=costs, favorites=favorite_ids(), options=options, category=category, area=area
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
    ids = favorite_ids()
    if meal_id in ids:
        ids.remove(meal_id)
    else:
        ids.append(meal_id)
    save_favorites(ids)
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
    query = request.args.get("q", "").strip()
    category = request.args.get("category", "").strip()
    area = request.args.get("area", "").strip()
    sort = request.args.get("sort", "")
    if query:
        meals = [meal for meal in meals if query.lower() in meal.get("strMeal", "").lower()]
    options = filter_menus(meals, category, area)
    meals = sort_by_cost(filter_meals(meals, category, area), costs, sort)
    return render_template(
        "saved.html", meals=meals, costs=costs, favorites=ids, query=query,
        options=options, category=category, area=area, sort=sort
    )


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
    Stored in the visitor's session cookie; returns a copy that is safe to change."""
    data = session.get("plan", {})
    if not isinstance(data, dict):
        data = {}
    return {key: list(ids) for key, ids in data.items()}


def save_plan(data):
    session["plan"] = {key: ids for key, ids in sorted(data.items()) if ids}
    session.permanent = True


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

    def total_of(some_days):
        return round(sum(day["total"] or 0 for day in some_days), 2)

    # Week view: the week's total. Month view: the month's total (its own days only),
    # plus a total for each row of the calendar (a full Monday-Sunday week)
    period_total = total_of([day for day in days if day["in_month"]])
    week_totals = [total_of(days[i:i + 7]) for i in range(0, len(days), 7)]

    saved = [meals_by_id[meal_id] for meal_id in saved_ids if meal_id in meals_by_id]
    return render_template(
        "plan.html", view=view, anchor=anchor, label=label, days=days, today=today,
        prev_date=prev_date, next_date=next_date, costs=costs, saved=saved, options=options_in(saved),
        period_total=period_total, week_totals=week_totals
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
