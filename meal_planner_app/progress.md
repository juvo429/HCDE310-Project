# Progress
A user can search for a meal by name and maximum price, see its estimated cost, save it with the bookmark, and see it in their Saved Recipes.


## Main Flow
- [ ] Search a meal by name and max estimated cost.
- [ ] Receive live search results from TheMealDB.
- [ ] See estimated ingredient costs (currently approximate demo values).
- [ ] Save a recipe using its bookmark.
- [ ] See the recipe on Saved Recipes.
- [ ] Restart the app and confirm the saved recipe remains.

![Main Flow Diagram](/HW6/hw-6-diagram.jpg)

## JSON Persistence
- [ ] `favorites.json` loads with `json.load()` or defaults to an empty list of IDs.
- [ ] Bookmark toggles the meal ID.
- [ ] Updated favorite IDs save with `json.dump()`.
- [ ] Confirm favorite persists after restart.

## Recording
- Recording link: (add after recording)


## Changes from P2
TheMealDB is used live for recipe information. This starter version uses a small approximate ingredient-cost table instead of the planned BLS-derived prices; update this before claiming prices are BLS-based. Favorites and meal plan are stored in JSON files.
