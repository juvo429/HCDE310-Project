# AI Use Log

Chat Log:

## 1. Recipe info page

**Me:** *(attached a photo of my lo-fi sketch of the recipe-info page)*
> here is the lofi sketch i did for the recipe-info page for the website i am building. please create this in html in the correct page under Sandbox. Add a very simple ui style and only use wording i used in the sketch. let me know if you have any questions before implementing. this html page is still a prototype so no links need to work. it would be nice to add hover states over relative components. Also use a green and white color scheme since this is a food related app.

**Claude:** Built `recipe-info.html` from the sketch:
- **Nav bar:** "APP LOGO", a "Browse" search bar, a price slider from "$" to "$$$", calendar and profile icons.
- **Header:** back arrow, "meal_name", a "Save" button and a star button.
- **Content:**
  - An image placeholder with an X.
  - "category: category" and "area: area" next to a "10.46 $" price box.
  - "INGREDIENTS:" with four numbered rows, each ending in a "$" button.
  - "Recipe:" with "Step 1:" and "Step 2:".
- **Placeholders:** grey bars where the sketch had squiggly lines, so no new wording was added.
- **Style:** green and white colours, with hover states on the interactive parts.

## 2. Recipe info changes

**Me:**
> get rid of the star button and just have the save one. have the save icon fill in when the save button is hit so the user knows the recipe has been saved. Next to the big price under the image, add an "Estimated Cost" label, and add the same over the price column under incgredients

**Claude:**
- Removed the star button.
- Made Save an on/off toggle that fills in its bookmark icon when saved.
- Added an "Estimated Cost" label next to the main price and as a heading over the ingredient price column.

## 3. Search and meal plan pages

**Me:** *(attached a photo of my lo-fi sketches of the search page, the meal plan page and a close-up of a search result card)*
> here is the sketches for meal-plan and search, please follow the same design style for these pages, and ask me any questions needed before implementing

**Claude:** Described how it read the sketches and asked four questions before building:

| Question | My answer |
|---|---|
| Should drag & drop from Saved Recipes to the calendar actually work? | Make it work |
| The search sketch's nav has a bookmark icon. Add it to all pages? | Don't add it to any page |
| What should the price pill on search cards say? | "#.##$" |
| What should the small meal cards show? | Image + meal_name |

Then it built both pages:
- **`search.html`:**
  - "Results for "Chicken"" with "#results" on the right.
  - A 3×3 grid of cards, each with an image, a save button that toggles, "meal_name", "category - area" and a "#.##$" pill.
- **`meal-plan.html`:**
  - "MY MEAL PLAN" with a "week view" button.
  - Columns for Monday through Sunday (Sunday added as noted on my sketch).
  - A "Saved Recipes" sidebar with a "Search" bar and a filter icon.
  - Working drag & drop: dragging a saved recipe into a day copies it, dragging between days moves a meal, and dragging a meal back to the sidebar removes it.

## 4. First colour palette

**Me:** *(attached a palette image: Vegetation #53C59A, Terrestrial #2C7155, Purple Illusion #B6BDED, Jaffa #E37E4C, Radiant Moon #E2E4F2)*
> use this as the color palette for any accents in the app. use your judgement and create a color hierarchy that makes sense (you dont need to use all the colors)--please stick to using the color black for the main bulk of body text, as well as a shade of white for the main page background

**Claude:** Set up colour roles on all three pages:
- Terrestrial as the primary colour (labels, buttons, icons).
- Vegetation as the secondary colour (hover borders, slider).
- Jaffa as the accent for prices only.
- Black body text and an off-white page background.
- Left out the purple and lavender colours.

## 5. Second colour palette

**Me:** *(attached a new palette image: Cannoli Cream #EEEDDB, Rooftop Garden #9DAE8F, Satin Deep Black #1A2223, Kelp #4B5242, Dried Tomatoes #A86658)*
> use this palette instead

**Claude:** Swapped in the new palette, keeping the same roles:
- Kelp as the primary colour.
- Rooftop Garden as the secondary colour.
- Dried Tomatoes as the accent for prices.
- Satin Deep Black for body text.
- Cannoli Cream for hover fills and day headers.
- A warm off-white page background.

## 6. Image placeholders

**Me:**
> make the image placeholders lean more towards green

**Claude:** Changed the image placeholders on all three pages to a light green background with Rooftop Garden X lines.