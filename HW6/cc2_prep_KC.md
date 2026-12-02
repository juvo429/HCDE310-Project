Make cc2_prep_<your-initials>.md. Pick one function or route in your project that you understand well. Without AI, write:
What it does, in 2–3 plain sentences. Point to where it sits on your team's diagram.

What happens if the input is empty, the API fails, or the JSON file doesn't exist yet

One small change you could make by hand (for example: add a field, change a message, sort the results), and which lines you'd touch

The commit where this code last changed (paste the link)

Look back at your HW5. Open your HW5 findings.md. Without AI, add to your cc2_prep_<your-initials>.md:
One problem in the AI's app that you or the AI review found, in your own words: what went wrong and how you'd spot it next time
Does your project have the same kind of problem anywhere? Where, or why not?

## Code
```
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
```

## What it does
toggle_favorite allows the user to save recipes for quick access from the saved recipes page and meal planner. When the user toggles the "save" button, the method checks the favorites file to see if the meal's ID is already on the list-- if it is not already on the list, then it is added, and if it is already on the list, it is removed. Then, the method saves the updated version of the favorites file.

## What if there is an empty input?
There should not be a case where there is an empty input because the save button only displays on cards for recipes/recipe pages. The recipe cards won't display without successfully being able to access the API and getting the recipe information.

## Small change I could add by hand
Right now, when the app saves a meal, it gets added to the end of the list--which means it will show up at the bottom of the saved meals page. I could change the code to insert the meal id at the start of the list rather than the end.

## Commit Link
https://github.com/juvo429/HCDE310-Project/commit/97b73d16cb5ba7703b803fa7b879c43e0e11fb7d

## Problem from HW5
### One problem the AI found in my HW5
- Error handling: "exception Exception" is broad and makes it hard to debug

### One place our project could have a more clear error message
When a search returns nothing, the app displays a results screen with the message "No meals found under the cost __", even when there is no price limit from the user. Maybe we should consider a different error message for all scenarios where there are no results for a search term at all, before taking budget into account. For example: "No results for the search term 'xxxx'".
