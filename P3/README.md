## Who it's for
Our target users are college students who are trying to cook for themselves while staying within a limited budget. Many students struggle to find affordable meal options and spend time searching for recipes that fit their financial constraints.

## What they get
Users receive a budget-first meal planning experience that helps them find recipes within their spending limit before selecting a meal. Unlike traditional recipe apps, our app prioritizes affordability and combines recipes, ingredients, and estimated costs in one place, making meal planning easier and more efficient.

## Design choices, and why
We designed our project as a web app so users can search for recipes, look at estimated costs, save recipes, and plan their meals in one place. Users can search for a meal and set a maximum budget to filter out meals that are estimated to cost more than what they want to spend. Recipes can also be saved so users can come back to meals they are interested in without searching for them again

The meal plan includes both weekly and monthly views because users may want to plan for the current week or look further ahead. Users can add meals to specific dates and move meals around in their plan.

We also considered what happens when something goes wrong. If TheMealDB cannot load recipes, the app displays an error instead of crashing. If BLS is temporarily unavailable, the app can continue using previously saved price data. If an ingredient cannot be matched to either BLS or our supplemental price data, the app does not guess its price and leaves that ingredient unpriced.

## Technical choice, and why
Our two outside resources are TheMealDB and the Bureau of Labor Statistics API. TheMealDB provides the recipe information, such as recipe names, ingredients, measurements, and instructions. BLS provides average U.S. price data for some food ingredients.

For ingredient pricing, our app checks BLS first. If BLS does not have a usable price for an ingredient, the app checks our supplemental ingredient price JSON file. We chose this order because we wanted BLS to remain our primary source while still being able to estimate the cost of more ingredients that BLS does not cover.

Our app also saves BLS price information in ingredient_prices.json. This allows retrieved BLS prices to be reused instead of requesting the same information every time the page loads. Our supplemental_ingredient_prices.json file contains additional researched ingredient prices along with information about their sources.

Our depth item is the meal-planning calendar. Users can view their plan by week or month, add recipes to specific dates, remove them, and move meals within their plan. The app also calculates estimated costs for the meals being displayed. 

## How to run it
1. Clone the repository and open the project folder.
2. Make sure Python is installed.
3. Open a terminal in the project folder.
4. Run py -m pip install -r requirements.txt on Windows. On Mac, use python3 -m pip install -r requirements.txt
5. If needed, copy .env.example to .env and add the required local environment values.
6. Run py app.py on Windows or python3 app.py on Mac.
7. Open http://127.0.0.1:5000/ in a browser.

## What's hand-written vs. Ai-generated
AI was used to help build and refine parts of the app, while our team reviewed the changes, tested the app, and made adjustments based on how we wanted the features and design to work.

## Limitations and next steps
One limitation our app has is that BLS only provides average prices for select food items, which means some specific ingredients from TheMealDB are missing. BLS prices are also U.S. city averages rather than prices from a specific grocery store, so our estimated meal costs will not necessarily match the prices a user sees when shopping.

Another limitation is that our supplemental ingredient list cannot cover every possible ingredient from TheMealDB. If an ingredient cannot be matched to either BLS or the supplemental list, that ingredient is left out of the estimated meal cost rather than having the app guess a price. This means some meals may have incomplete cost estimates.

## Important Next Step
1. Improve the ingredient price data, by finding a better way to retrieve current grocery prices. This would help make our estimated meal costs more accurate and keep the prices from becoming outdated.

### Expand ingredient coverage. 
Another next step would be finding prices for more of the ingredients from TheMealDB so that fewer ingredients are left out of the estimated meal cost.

### Make improvements based on user testing. 

1. Meal Plan - Add a 2nd method for users to add recipes to their calendar via clicking into the day and adding a recipe via a pop up.

2. Searching - Add filters for searching based on meal type and cuisine type as listed in the API.

3. Saved Meals - Add the same filters from searching when viewing saved meals, as well as a way to sort through saved meals via price point.

## Demo Video link

![Demo Video](./P3/app-recording.mp4)