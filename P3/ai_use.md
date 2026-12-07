# Kenzie - My AI use followed the stage listed at the top of the assignment: 4.

# Reflection:

## 1 thing that went wrong

After completing user testing and doing analysis on the results, I compiled a short list of changes for Claude to make to the app.

Claude had issues implementing one of the changes--which was also the change that we needed the most based on the user walkthroughs in the app.

The instruction: "Meal Plan - Add a 2nd method for users to add recipes to their calendar via clicking into the day and adding a recipe via a pop up."

Claude added a button in the top row of the calendar next to the date, however it clashed visually with the date, and didn't align with how some of our testers were initially trying to add recipes to their meal plan.

This was honestly just another reminder that Claude isn't going to be as good at design as we are! And, I also should have added more detail to the instructions, or sent a sketch of what I wanted. After sending another prompt, I got the (+) button into the actual list section of the column.

# Chat Log from Claude chat in VS Code:

## 1. Running the app

**Me:**
> can you open the app for me

**Claude:** Started the Flask app in `meal_planner_app/` and opened it at http://127.0.0.1:5000.

## 2. Hosting on Vercel

**Me:**
> is it possible for me to run this app on vercel

**Claude:** Said yes, but Vercel can't keep files the app writes (`favorites.json`, the meal plan file), so saved data would disappear. Gave options for where to keep it instead.

**Me:**
> lets do option 1

**Claude:** Moved favorites and the meal plan into each visitor's browser (a Flask session cookie that lasts a year) instead of JSON files:
- `app.py`: `favorite_ids()`, `save_favorites()`, `load_plan()` and `save_plan()` now read and write the session.
- The price cache save no longer crashes when the server can't write files.
- Removed test-only packages from `requirements.txt`.
- Added "Deploy on Vercel" steps to the README (Root Directory `meal_planner_app`, a `FLASK_SECRET_KEY` setting).

## 3. Importing the repo into Vercel

**Me:** *(attached a screenshot of the Vercel import error)*
> is this the right link?

**Claude:** Said the link was right, but the repo is private and owned by Julie, so my Vercel account couldn't see it. Gave options: Julie sets up Vercel, or she gives access.

**Me:**
> do 2 for now

**Claude:** Wrote steps for Julie to set up the Vercel project herself.

## 4. Setting up Gemini

**Me:**
> how do i open gemini in my vs code

**Claude:** Explained how to open the Gemini Code Assist extension and the Gemini CLI.

**Me:**
> are you able to use gemini yourself to get more data for the supplemental ingredients prices json?

**Claude:** Said it could run the Gemini CLI from the terminal once it was installed, and check Gemini's answers before adding them.

**Me:**
> i got gemini cli! what should we do next

**Claude:** Suggested first finding which ingredients have no price, so Gemini only researches the gaps.

## 5. Finding price gaps

**Me:**
> lets JUST look for gaps in the following search results: Chicken, Pancake, Dessert

**Claude:** Wrote a script that runs those searches and lists every ingredient with no price, and why:
- Some had no price at all.
- Some matched the wrong price (for example "peanut butter" matching butter).
- Some had units the app couldn't convert (cups of flour, cloves of garlic).
- "Dessert" returned 0 results, because TheMealDB searches by recipe name and Dessert is a category.

Suggested code fixes plus a list of ingredients for Gemini to research.

**Me:**
> lets do your suggestions

## 6. Gemini CLI problems

**Me:**
> install

**Me:** *(pasted a PowerShell error saying scripts are disabled, so gemini.ps1 can't run)*

**Claude:** Suggested running `gemini.cmd` instead.

**Me:**
> Failed to sign in. Message: This client is no longer supported for Gemini Code Assist for

**Claude:** Switched the CLI to an API key login and explained how to save the key.

**Me:**
> i saved the api key

**Claude:**
- Fixed the key file's format without showing the key.
- Tried several Gemini models, but they returned "unavailable" or "quota exceeded" errors.
- Stopped using Gemini.

## 7. Price fixes and research

**Me:**
> do the fixes that dont need gemini and then do the rest of the ingredient searches yourself, and update the source description

**Claude:**
- **Unit conversion rewrite (`app.py`):**
  - Weight, volume and count units.
  - Approximate cup weights, item weights and densities for about 80 ingredients.
  - Number words ("two"), ranges ("2-3") and "pinch/dash".
- **Better price matching:**
  - The longest matching name wins.
  - Exact-only names ("oil" means vegetable oil).
  - A block list for wrong matches (peanut butter is not butter, garlic salt is not garlic).
  - Water and ice count as free.
- **Price research:** looked up 45 new store prices online (mostly Walmart) and added them to `supplemental_ingredient_prices.json` (38 to 83 entries).
- **Source description:** changed to "AI-assisted web research: Gemini (Nov 2026 entries) and Claude (Dec 2026 entries); single-retailer shelf prices".

**Me:**
> just to recap-- this has filled outsearches for chicken and pancake?

**Claude:** Gave the coverage for each search. Chicken went to 79% of ingredients priced and Pancake to 74%. The rest are mostly vague amounts like "Handful" or "1 Can".

**Me:**
> can you also do results for smoothie

**Me:**
> can you do salad too

**Claude:** Researched and added prices for those searches: Smoothie reached 100% of ingredients priced and Salad 77%.

## 8. Committing and merging

**Me:**
> commit

**Me:**
> can you merge to main

**Me:**
> push

**Me:**
> yes delete it

**Claude:** Committed the price work, merged it into `main`, pushed it, and deleted the branch.

## 9. Fixing the Vercel site

**Me:**
> julie made the project publlic and i made a vercel app for it but its not working for some reason. did i do the root directory incorrectly? can you check. https://hcde310-food-budget-project.vercel.app/

**Claude:** Found the site was showing the repo's files instead of running the app, because the Root Directory wasn't set to the app folder.

**Me:** *(attached a screenshot of the Root Directory set to `meal_planner_app/`)*
> is this correct

**Me:**
> i need help redeploying

**Claude:** Confirmed the setting and walked through redeploying. The site then worked.

## 10. Price box instead of slider

**Me:**
> app change: get rid of the slider and just have a text input for price max

**Claude:**
- Replaced the price slider with a "$" text box (blank means no limit) on the nav bar and the home page.
- The typed price is remembered between pages.
- `parse_price()` accepts "12", "$12.50" or "12 dollars".

## 11. Vercel not up to date

**Me:**
> do you know why my vercel app is not up to date

**Claude:** Explained that "Redeploy" rebuilds the same old commit. To get the latest code, make a new deployment from `main`, or connect the GitHub repo in Vercel's Git settings so every push deploys.

## 12. Liquid glass look

**Me:**
> try adding liquid glass effect to the ui

**Claude:**
- Added frosted, see-through panels, nav bar, inputs and buttons over a soft green background (`style.css`).
- Plain solid versions for browsers without blur and for users who turn on reduced transparency.

## 13. Search bug on the plan page

**Me:**
> searching from /plan doesnt work. can you check this?

**Claude:** Found my price box change caused it. A form with two text boxes and no button doesn't submit when you press Enter, so the nav search broke on every page except home. Added an invisible submit button to the nav form.

## 14. Profile page placeholder

**Me:**
> Add placeholder information for the user profile! Add a placeholder username, name, blank profile pic with a person outline, and a sign out button (non-functional button). This page is purely for prototyping purposes.

**Claude:** Added a grey profile picture with a person outline, a placeholder name and username, and a "Sign out" button that does nothing.

**Me:**
> get rid of the placeholder texton the profile page

**Claude:** Removed the grey placeholder bars under the profile, and their styles.

**Me:**
> set the name to "Student Name" and the username to hcde310student

**Claude:** Changed them to "Student Name" and "@hcde310student".

## 15. Changes from user testing

**Me:**
> based on user testing, i want to implement the following changes:
>
> 1. Meal Plan - Add a 2nd method for users to add recipes to their calendar via clicking into the day and adding a recipe via a pop up.
> 2. Searching - Add filters for searching based on meal type and cuisine type as listed in the API.
> 3. Saved Meals - Add the same filters from searching when viewing saved meals, as well as a way to sort through saved meals via price point.
>
> let me know if you have any questions about this before we implement! or if you need any more details on how to do this.

**Claude:** Read the code and asked four questions before building:

| Question | My answer |
|---|---|
| What should the day pop-up let users add? | Saved recipes only |
| If someone picks a filter without typing a search, what happens? | Filters only narrow a search |
| Which price sort options? | Low to high and high to low |
| Should the plan sidebar's filter icon (which did nothing) get the same filters? | Yes, wire it up |

Then it built:
- **Meal plan:**
  - Clicking an empty spot in a day (week or month view) opens an "Add to (day)" pop-up with saved recipes.
  - Week view got a "+" button too.
- **Search:**
  - Meal type and cuisine menus on the results page that narrow the results right away.
  - TheMealDB's own cuisine list has about 200 names, many with no recipes and some spelled differently from the recipes ("Indian" vs "India"). So the menu is built from the cuisines recipes actually use.
- **Saved page:**
  - The same menus, plus a sort menu ("Date saved", "Price: low to high", "Price: high to low").
  - The menus only show options found in your saved recipes.
- **Plan sidebar:** the filter icon now opens the same three menus.
- Flagged the new menu wording it added so I could change it.

## 16. Moving the + button

**Me:**
> on the schedule, move the (+) button into the middle of the column rather than on the header. lmk if u have questions!

**Claude:** Moved the week view "+" from the day header to the center of the day's empty space. Left the month view as it was and asked if I wanted it changed too.

## 17. Compressing the demo video

**Me:**
> can you compress my mp4 file so it will push

**Claude:**
- Found `P3/app-recording.mp4` was 108 MB, over GitHub's 100 MB limit.
- Compressed it to 5.5 MB at 1920 px wide and checked a frame to make sure text was still sharp.
- Rebuilt my two unpushed commits so the 108 MB file isn't in the history, keeping a backup branch.

**Me:**
> push

**Claude:** Pushed `main` to GitHub.

## 18. This log

**Me:**
> generate the ai log based on this chat, reference the p2 ai use md

**Claude:** Wrote this file in the same format as `P2/ai_use.md`.

# Julie - AI use stage 4

# Reflection
This time around I used ai a lot to work through certain bugs and issues with the code. it was helpful but not every solution ai offered was the correct one. It helped to steer me into the right direction of things but there was some cases of going around and around in a circle.

# Transcript
Me: I'm getting a TypeError saying "must be real number, not NoneType" when I click on a search result. Can you help me figure out what's causing it?

ChatGPT: This usually happens when the app tries to perform a calculation using a value that is None instead of a number. In your case, some ingredients may not have matching prices, so the total cost calculation receives a missing value. We should check how your cost calculation handles ingredients without prices instead of assuming every ingredient has a price.

Me: I don't remember adding those error messages. Are you sure my Meal Budget app doesn't already have the same problem?

ChatGPT: That's a good thing to check. We should look at your actual code rather than assume it has the same behavior as another version. The important part is finding where missing prices are handled and whether the app can display a recipe without crashing.

Me: Can you find the specific code part or function that is easy to explain for my assignment?

ChatGPT: Your search route is a good option because it has a clear purpose. It receives the user's search keyword and maximum cost, requests recipes from TheMealDB, calculates estimated costs, filters the results, and displays them. It's also a good example for explaining what happens when the input is empty or the API fails.

Me: What does it mean by the team's diagram?

ChatGPT: The team diagram is a visual explanation of how information moves through your app. For example, a user enters a search keyword, the Flask route receives it, the app requests data from TheMealDB, Python processes the results, and the website displays the recipes. You can also show where saved data is loaded and updated.

Me: I only have the free Gemini model, and this app has to be usable by anybody using Python. I don't want to make it dependent on something people have to pay for.

ChatGPT: Then we should avoid requiring a paid Gemini API. A better approach is to use your existing price data first and provide a fallback for ingredients that are not covered. We can keep the app usable without requiring users to have their own Gemini account or API subscription.

Me: Can I also just directly input extra price data from Google Gemini combining information from the internet?

ChatGPT: Yes. You can use Gemini to help research additional ingredient prices, review the information, and manually add verified entries to your supplemental JSON price file. That way, the app reads the saved data instead of making a live Gemini request every time someone searches for a recipe.

Me: What if the ingredient quantities don't match the units in the BLS price data? For example, the recipe uses cups but the price is per pound.

ChatGPT: That's an important limitation. The app shouldn't automatically assume that different units are interchangeable. We need appropriate conversions for ingredients where they're available, and we should avoid inventing conversions or prices. If a reliable conversion isn't available, the app should treat the estimate as unavailable or approximate.

Me: I'm uploading things to Vercel right now. Instructions are telling me to add flask_secret_key under environment variables and set a long random string. What should I put for the value?

ChatGPT: You can generate a secure random string using Python's secrets module. Since your app reads the environment variable as FLASK_SECRET_KEY, make sure the name matches exactly, including capitalization. Keep the value private and don't upload it to GitHub.

Me: Do I do this in VS Code terminal?

ChatGPT: Yes. You can run the Python command in the VS Code terminal, copy the generated value, and paste it into Vercel's environment variable settings. You don't need to put the secret directly into your Python source code.

Me: The page says 404 NOT_FOUND. What does that mean?

ChatGPT: A 404 means the requested page couldn't be found. With a Flask deployment, we should check whether Vercel is detecting the correct application file, whether the project root directory is set correctly, and whether the app's routes are being deployed. We should inspect the deployment logs before changing configuration unnecessarily.

Me: My Root Directory is meal_planner_app. The framework preset is Other. Should I change it?

ChatGPT: If Vercel is already detecting your Flask application, you can leave the framework preset as Other. The important part is that the Root Directory points to the folder containing app.py and requirements.txt. We shouldn't add unnecessary configuration if automatic Flask detection is working.

Me: My team members are editing the project and there's this deployment error saying the commit author doesn't have contributing access to the project on Vercel.

ChatGPT: This is a collaboration restriction, not necessarily a problem with your Flask code. Vercel's Hobby plan has limitations on deploying commits from collaborators on private repositories. We should consider whether the repository needs to remain private, whether the project owner can make the final commit, or whether a paid team plan is necessary.

Me: How do I make it so that anyone can deploy it?

ChatGPT: One approach is to make the GitHub repository public, after checking that it doesn't contain API keys, passwords, or other secrets. You can also add a Deploy with Vercel button to your README so other people can create their own deployment from your repository.

Me: What if I wanted to add a login system for the Profile tab because there's nothing on the Profile tab?

ChatGPT: We could add registration, login, and individual user profiles. Since your app is deployed on Vercel, we'd need persistent storage for user accounts and their saved information. Supabase is one option because it provides authentication and a hosted database, including a free plan.

Me: Is it possible to do with Vercel only?

ChatGPT: Vercel can host your Flask application, but it isn't a replacement for a persistent user database. You can use Vercel with an external service like Supabase to handle authentication and account storage.

Me: Is Supabase completely free?

ChatGPT: Supabase offers a free plan that includes authentication and database storage. It has usage limits and some restrictions, such as projects pausing after inactivity. For a student project, it can be a reasonable starting point without requiring a paid subscription.