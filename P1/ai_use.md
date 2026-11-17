My AI use followed the stage listed at the top of the assignment: 4

Reflection: I didn't really need ai much for this assignment since a lot of it was brainstorming and thinking ideas through ourselves rather than through ai. Used ai when it came to figuring out certain ideas and refining.

Transcript:
[Sent AI use card and assignment spec]
You’ve shared the P1 Concept Sketches assignment and the AI Use Card, but no question yet, so I’m not sure what you’d like from me. It’s also due today at 10am, so I’ll keep this short.

The assignment says AI is fine for brainstorming only after your own first round, and for reading API docs. Writing the concepts, flows, and states should be done with AI off. Whatever we discuss also needs to go in your ai_use.md as a full transcript.

So the best way for me to help is for you to paste your own rough first-round ideas, even just a few lines on who you’d build for, what data you’d use, and which depth item might fit. From there I can:

Push on whether each concept passes the bar (what people get that they couldn’t from separate tabs or an existing app)
Suggest other data sources or depth items worth considering
Point out gaps in your empty, error, and loading states
Help you read API docs for any source you’re considering

What do you have so far, or is there something specific you wanted from me?

Help me brainstorm ideas

Quick flag: the assignment says brainstorming with AI comes after your own first round. If you haven’t jotted down a few of your own yet, take five minutes to do that first (even bad ones), then use what’s below to stretch them. Either way, log this chat in ai_use.md.

Questions to jump-start your own round

Who do you know personally who has a recurring annoyance (a roommate, a parent, a club, a teammate)? Specific people make better audiences than “students.”
What do you check across 2-3 tabs every week?
What place do you spend time in (a dorm, a bus stop, a gym, a lab) that has no good info display?

Sparks, one per depth item (swap in your own audience and data)

Acts over time: A weekly digest for commuters at one Link station that combines transit arrivals (OneBusAway) with weather and campus events, and emails only when your usual route is disrupted.
Made for a place: A display for a student co-op or lab space showing who’s in, the next bus, and today’s weather, built to run on a wall screen.
Multiplayer: A shared “what should we cook/watch/play” board for a friend group or household, where everyone’s dietary limits or availability pull from one source and votes update live.
Lives in a channel: A Discord bot for a hobby club (climbing, board games) that pulls event or conditions data and remembers each member’s preferences in JSON.
Many lenses: A page for one hiking trail or one neighborhood showing weather, air quality, trail conditions, and sunset time, so a specific group (e.g., photographers, runners) sees what matters to them.
AI step with a human check: An LLM that summarizes a long public document stream (city council agendas, course reviews) for a group like renters or transfer students, with a review page where they correct the summaries.

To sharpen any of them: name the group an existing app misses, and say what they’d get that separate tabs can’t give them.

Which of these (or your own ideas) feel closest to something you or someone you know would actually use? I can help you push on one or two.

is it possible to make an app that compares the pricing of certain items between all of the user's favorite storefronts

Yes, it’s possible, but the hard part is data access, not the app itself. Most storefronts don’t offer public price APIs, so your choice of stores will largely decide what’s feasible.

Ways to get prices

Official APIs: Some retailers have free developer APIs with product and price data, such as eBay, Best Buy, and Kroger (which also covers its sister grocery brands). Others, like Amazon, gate pricing behind affiliate programs.
Aggregator APIs: Services like SerpApi (Google Shopping results) or Keepa (Amazon price history) cover many stores in one call, but free tiers are small, so check the limits.
Datasets: Open Food Facts gives product info but not live prices.
Scraping: This is brittle, often blocks you, and may violate a store’s terms. I’d avoid it for a class project.

Also check the PythonAnywhere free tier. I believe it only allows outbound requests to a whitelist of sites, so confirm your chosen APIs are allowed before you commit. That’s worth verifying in their docs.

Where it could fit the assignment

Depth item: “Acts over time” is the natural match: a scheduled task checks prices and emails or alerts someone when a saved item drops. “Many lenses” also works if you show price, price history, and availability together.
Saved data: The user’s favorite stores and tracked items go in a JSON file.
Error states: A store’s API is down, an item isn’t found at one store, or a price is stale. Showing partial results with a note (“3 of 4 stores responded”) is a good design choice.

The catch is the bar. Google Shopping, CamelCamelCamel, and Honey already exist, so “compare prices” alone won’t pass. Narrow it to a group they miss, for example:

Students splitting a grocery run across two or three nearby stores, with a shopping list that suggests where to buy each item
People buying secondhand textbooks or gear across several marketplaces
A household tracking staples (diapers, pet food) with unit-price comparisons, since package sizes differ

Who do you picture using this, and which stores do they actually shop at? That will tell us which ones have usable data.

what about the many sources depth item, if it takes the same product and uses it's info from different sources

Yes, that works. The depth menu calls it “Many lenses”: several sources on one thing, shown together so people learn something new. A single product is a good “one thing.”

The catch is that “same product, multiple stores, compare price” is just price comparison, which Google Shopping already does. Many lenses is strongest when each source answers a different question about the product, so the combined view tells you something no single source does.

Lenses you could stack on one product

Price: current price across a few stores (the part everyone expects)
Price history: is this a good deal or a fake sale? (Keepa for Amazon items, or your own JSON log of prices over time)
Reviews or reliability: ratings from a store API, or a dataset like Amazon reviews
Product facts: ingredients, nutrition, specs (Open Food Facts for groceries)
Environmental or safety info: recalls (CPSC and FDA recall APIs are public), Nutri-Score, eco-scores
Availability or place: in stock at a store near you (Best Buy and Kroger APIs support this)

The design question you’d be answering: which lenses matter to your group, and how do you show them together (a verdict banner, a chart, a side-by-side card)? That choice is the project.

Ways to make it pass the bar

Groceries for people with dietary needs: Same item across stores, plus Open Food Facts for allergens and ingredients, plus unit price. Someone with a nut allergy or on a budget gets one answer instead of three tabs.
Baby or pet products: Price, recall alerts, and reviews together, for parents who care about safety as much as cost.
Secondhand or refurbished gear: Price across marketplaces plus new-price history, so a buyer knows if “used” is actually a deal.

Combining depth items: You can pick more than one. Many lenses plus Acts over time (alert me when this product drops below its usual price) makes a stronger concept, and a scheduled check also gives you the price history for free.

Two cautions: each extra source is another API to handle errors for, and mismatched identifiers are a real problem. Stores don’t share product IDs, so you’d match on UPC/barcode or search by name. UPC is far more reliable, and Open Food Facts and Kroger both support it.

Who’s the person you’d build this for? That decides which lenses to pick.

Here are my ideas: 

## 1
Meal Planner/Budgeting App
    Audience: For those looking to save money on food and wanting to plan out their meals for the week

    Value: People would not only save money through this but it would be a good idea to hit certain nutrition goals and it works around what the user wants

    Data: TheMealDB API, may include data containing pricing information and nutrition information

    Depth Item: Many lenses, takes different sets of data and combines them into the app, may include AI step with human check if the user wanted to input certain specifications and have ai search through the databases

## 2
Makeup App
    Audience: People (makeup enthusiasts, cosmetologist, etc) looking for affordable makeup, makeup beginners comparing products from different brands, and users searching for vegan or cruelty-free cosmetics. 

    Value: It will help users discover and compare makeup products based on brand, product type, price, ratings, and ingredients or tags such as vegan and cruelty-free. 

    Data: The makeup api provides product information such as product ID, brand, product name, price, product type, ratings, and tags.
    Example: e.l.f. Bronzer Palette ($7.99). 
    
    Depth: Gives individual product-level information that users can filter and compare. The data may become outdated because the API is a free public project without guaranteed maintenance.

## 3
Discord Large File Viewer
    Audience: People who use Discord but don't have nitro to upload large files

    Value: It removes the paywall for Discord and makes it easier to show large files/videos to other people without having to pay for it

    Data: Discord API and an API that would support video storing and streaming

    Depth Item: Lives in a channel, lives inside Discord

Nice, you have three genuinely different concepts, which is what the assignment asks for. Here’s feedback against the rubric (audience, value, depth item, data fit), plus what’s still missing from each.

1. Meal planner / budgeting

Strength: The audience and the problem are clear. Saving money while hitting nutrition goals is a real tension.
Data gap: TheMealDB has recipes and ingredients but no prices or nutrition. You need real sources for those: Kroger’s API for prices (and store location), and USDA FoodData Central or Open Food Facts for nutrition. Without them, “many lenses” has only one lens. “May include pricing” won’t hold up in the Data row.
Bar: Apps like Mealime and Eat This Much exist. Name the group they miss (e.g., students cooking for one on $50/week, or people with a specific diet) and say what you’d do for them.
Depth item: Many lenses fits once the sources are real. I’d drop the AI step unless you can say what the person reviews and corrects. Otherwise it reads as bolted on.
Sketch idea: The weekly plan screen showing cost per meal, total vs. budget, and a nutrition summary.

2. Makeup app

Strength: Specific audiences (beginners, vegan or cruelty-free shoppers) and a concrete example.
Weak spot: Your depth item says “product-level info users can filter and compare,” but that’s not one from the menu. Filtering and comparing is the base app. You need to pick one (Many lenses, Acts over time, etc.) and say what it adds.
Bar: Sephora and Ulta already have filters. The makeup API alone isn’t enough, so add a second lens: ingredient safety (Open Beauty Facts has ingredients, and EWG-style scores or allergen checks), price history, or an “acts over time” alert when a product drops in price or a vegan item is restocked.
Risk: You noted the API is unmaintained. Good catch. Check it still responds, and design the error state around stale or missing data.

3. Discord large file viewer

Strength: Lives in a channel is the clearest depth item match, and the pain point is real.
Problems to resolve: Hosting and streaming video costs money and storage, and PythonAnywhere’s free tier has tight limits. Also, “Discord API” isn’t an outside resource in the sense the assignment means; you need a data or storage source beyond it. Check whether your storage API has a free tier and file-size cap, and whether that’s realistic for testers. There’s also a terms-of-service angle (Discord’s rules on working around Nitro limits) worth reading before you commit.
Reframe option: The “outside resources” could be a file host or a video link provider, with the bot posting an embedded link and remembering what’s been shared in JSON.

What’s still missing across all three

A sketch of the key moment for each
User flows with empty, error, and loading states (e.g., “no meals under budget,” “API down,” “searching…”)
One sentence each on what AI would be good and bad at in building it

To decide which is strongest: concept 1 has the most room to pass the bar if you commit to real price and nutrition sources, concept 2 needs a clearer depth item and a second lens, and concept 3 is the most technically risky. Which one are you most excited about? I can help you tighten that one first.

what would be ideas for "diagram or list out an initial draft of the user flow, plus its empty, error, and loading states." considering idea 2, the makeup app

Here’s a starting draft for the makeup app. I’ve assumed a second source (e.g., Open Beauty Facts for ingredients) as your “many lenses” piece, so swap that out if you choose another depth item.

Draft user flow

Landing / first visit: The user picks what matters to them (vegan, cruelty-free, budget cap, product type). Preferences are saved to JSON, so returning users skip this step.
Browse results: A grid or list of products matching the filters, each with brand, name, price, rating, and tags.
Product detail: One product with the makeup API info plus the second lens (ingredients, flagged allergens, “vegan claim confirmed/unconfirmed”).
Compare: The user adds 2-3 products to a compare view and sees them side by side.
Save / shortlist: Saved items persist between visits (JSON).
Return visit: Opens to the saved shortlist and preferences.

Empty, error, and loading states by screen

Screen	Loading	Empty	Error
Browse results	“Finding products...” skeleton cards or spinner	“No vegan lipsticks under $5. Try raising your budget or removing a tag” with one-click buttons to loosen filters	Makeup API is down or times out: “Couldn’t reach the product database. Try again” plus a retry button
Product detail	Show the basic info right away, with a “Checking ingredients...” placeholder for the second source	“No ingredient data found for this product” (explain it isn’t the same as “no ingredients”)	Second source fails: still show the product, with a note that ingredient info is unavailable
Compare	Brief spinner if data is refetched	“Add 2 products to compare” with a link back to browse	One product’s data is missing: show “Not available” in that cell instead of breaking the table
Shortlist	Quick load from JSON	“Nothing saved yet. Browse products to start”	A saved product no longer exists in the API: show “This product is no longer listed” and let them remove it
First visit / preferences	None	N/A	JSON file is missing or corrupted: fall back to default preferences instead of crashing

Quirks to design for

I believe this API has many products with missing or null ratings, prices of 0, and broken image links. Check a few real responses and design for them: a placeholder image, “No ratings yet” instead of a blank, and hiding or flagging $0 prices. This is a good thing to mention in your error states since it comes from real data.
Partial success is a design choice worth naming: show what you have rather than failing the whole page.

Format ideas

A paper sketch of the flow with arrows between screens, photographed, is fine for the assignment.
Or write it as a Mermaid diagram in p1.md, with boxes for screens and diamonds for decisions (“results found?”).
Mark the empty/error/loading states in a different color so they’re easy to spot.

Before you finalize, decide which depth item you’re committing to. If it’s “Acts over time,” add a branch to the flow: the user sets a price-drop alert, a scheduled task checks it, and an email goes out. Which are you leaning toward?