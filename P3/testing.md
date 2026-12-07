# Testing

## Usability Testers
### Requirements
Testers must be current undergrad university students living on/near campus (not living at home with parents) who manage their own food and cooking.

Our Testers:
Tester A - University of Washington undergrad, living in on campus apartment
Tester B - Western Washington University undergrad, living in off campus apartment
Tester C - University of Washington undergrad, living in off campus apartment

## Testing Procedure
Testers are instructed to complete the a procedure without any guidance from us. They are instructed to walk through their thought process as they go through the steps, telling us what they are looking for/doing/anything they are confused about or having trouble with. Users should be able to navigate through the procedure in under 5 minutes.

### Introduction 
*Explain to testers:*

This app is a meal planning and budgeting app created for university students on a budget. The app has the following features: 
- Browse recipes
- View recipe prices based on national average ingredient prices
- Save recipes
- Create meal plans

I will give you a set of instructions to follow, and you should navigate through the app accordingly. I am not allowed to give you any specific information on where to find certain features within the app. 

Walk me through what you are doing as you go through the app. (e.g. "I'm searching for X recipes now", "I'm looking for a button to save this recipe", "I'm having trouble finding X", etc.) 

### Procedure
1. Set the maximum budget to your desired value
2. Search for "salad"
3. Browse results and "save" 1+ recipes
4. Do the same thing with searches for "chicken" and "pancakes"
5. Go to the meal planner and create a meal plan for this Friday and Saturday using the recipes you have saved.

### Feedback
Ask users the following questions:
1. were there any parts of the procedure you had trouble understanding/completing? OR Was there one part that stood out to you as the most difficult part to complete?
2. are there any features you would find helpful that you think we should consider adding to the app?

## Testing Results

### User A
#### Procedure
- Found budget input and put 1000
- searched salad through browse meal search bar
- clicked bookmark for first 2 results to save them
- noticed "save recipe" hover pop up
- repeated for pancakes and salad searches
- went to calendar for meal planner first try
- tried clicking into friday
- tried dragging and dropping next

#### Feedback
1. wasn't "obvious" how to add saved meals to the meal plans, but he got it right on his second guess (first actionw was to click on the day). Everything else worked on the first try.
2. Suggested adding a drag and drop instruction on the calendar to reduce that confusion. Would ike to be able to sort through saved items via price/category, and would like to have a minimum setting for searching.

### User B
#### Procedure
- was able to put in budget and search for recipes
- saved via bookmark button and got feedback as "saved"!
- found meal planner first try
- had a bit of trouble finding drag and drop for meal planner first (she has it in split screen, - so its a little harder for her to see the options)
- was able to add pancakes above chicken fried rice.
#### Feedback
1. only thing she didnt know instinctively was to drag and drop the recipes, but she said she figured it out really quickly
2. liked being able to search with budget, and liked that you can see todays meal plan on the home page

### User C
#### Procedure
- User was able to succesfully navigate through procedure without any instructions. 
- Quick moment of hesitation before figuring out drag and drop for meal planner, however did not make any comment on it. She tried to click into the day before trying to drag and drop the cards directly into the schedule.
#### Feedback
2. suggested saved recipes number--trouble knowing if recipes were actually saving! consider adding category and meal type filters to search function

## Summary of Findings

All 3 users had a smooth experience navigating through the majority of the procedure. Users were able to set their budget, search, and save recipes smoothly with no incorrect clicks.

All 3 users experienced adding recipes to the meal plan as the primary pain point. It took everyone 2 tries to figure out they could drag and drop the cards, with 2 users trying to click into the individual day first.

2 users suggested adding some sort of filter for looking through recipes.

## Implemented Changes Based on Findings

1. Meal Plan - Add a 2nd method for users to add recipes to their calendar via clicking into the day and adding a recipe via a pop up.

2. Searching - Add filters for searching based on meal type and cuisine type as listed in the API.

3. Saved Meals - Add the same filters from searching when viewing saved meals, as well as a way to sort through saved meals via price point.