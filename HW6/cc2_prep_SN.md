## Function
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

## What it does
This function displays all of the recipes that the user has saved. It gets the saved recipe IDs from the favorites file, retrieves the information and cost for each recipe, and also lets the user search through their saved recipes by name.

On our team's diagram, this function is shown in the Saved Recipes section where the app accesses favorites.json, gets the saved recipes and their costs, and then renders the Saved Recipes page.

# Edge Cases

## Empty input:
If the user doesn't type anything into the search bar on the Saved Recipes page, the function doesn't filter the recipes and will display all of their already saved recipes, if there are any.

## API fails:
If TheMealDB API fails while the app is trying to get one of the saved recipes, the function skips that recipe instead of crashing the entire saved page.

## JSON doesn't exist:
The function gets the saved recipe IDs using favorite_ids(). If favorites.json doesn't exist yet, load_json() uses an empty list instead, so the saved page can still load but there won't be any saved recipes.

## One potential change
One change I could make is to sort the saved recipes alphabetically by their recipe name. This could make it easier to look through saved recipes when the user has a lot of them.

I would add the sorting after the for meal_id in ids: loop and before the search filtering and render_template().

## The commit
https://github.com/juvo429/HCDE310-Project/commit/f85ca43cb2bd191a587bcebb4c9ac83848891b15

## HW5 Look Back
One problem with the AI's app was that it used except Exception, which is really broad and could make it hard to figure out what actually caused an error. Next time, I would check if the code catches specific errors instead of handling every error the same way.

My current project uses requests.RequestException instead, which specifically handles problems with the API request. If one saved recipe fails to load, it skips that recipe and continues loading the rest instead of crashing the page. One thing that could still be improved is telling the user that a recipe failed to load instead of just skipping it.