# Function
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

# What it does
This function lets the user enter a maximum price and lets them search recipes by name. It gets recipes from TheMealDB, calculates the recipe costs and filters out the recipes that are over the budget.

# Edge Cases
## Empty: 
The app just stays on the homepage and doesn't search for anything

## API fails:
the app has a message saying "Could not load recipes right now. Please try again."

## JSON doesn't exists:
it starts with an empty file so that when there's no favorites it's empty so that it can run without crashing. This is done through the load_json() function which pulls up the favorites data.

# One potential change
One change that I would do is to add an option to sort the generated meals by pricepoint, either from highest to lowest or lowest to highest.

Would have to change stuff in the app.py with an if/elif statement that takes the user's sorting selection ("if sort_order = low") and sorts the meal options in that way. Also would need to add a dropdown option in the index. 

# The commit
https://github.com/juvo429/HCDE310-Project/commit/f85ca43cb2bd191a587bcebb4c9ac83848891b15

# HW5 Look back
One of the problem's with the AI's app was that it showed the actual error to the user whenever things went wrong which could be a lot of information to take in at once and isn't easy to understand. I'd probably do a lot of testing of edge cases to see if error messages work correctly and that the user isn't getting a lot of information dumped onto them when something goes wrong.

My current app displays an error message for when an invalid value is inputted into the program rather than dumping all the error information onto the user. The part from the code above is: 
    except (requests.RequestException, ValueError):
        flash("Could not load recipes right now. Please try again.", "error")

I will still need to adjust and check through the website for additional errors and edge cases