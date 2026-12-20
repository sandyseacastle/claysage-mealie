"""Seed a local test Mealie instance (API at :9000) with realistic content."""
import os
from pathlib import Path
import datetime as dt, json, sys
import httpx

BASE = os.environ.get("MEALIE_URL", "http://localhost:9000")
IMG = str(Path(__file__).with_name("seed-images"))

c = httpx.Client(base_url=BASE, timeout=60)
tok = c.post("/api/auth/token", data={"username": "changeme@example.com", "password": "MyPassword"}).json()["access_token"]
c.headers["Authorization"] = f"Bearer {tok}"

def ensure(path, name):
    r = c.post(path, json={"name": name})
    r.raise_for_status()
    d = r.json()
    return {"id": d["id"], "name": d["name"], "slug": d["slug"]}

RECIPES = [
    dict(key="mushroom-ragu", name="Weeknight Mushroom Ragu", cat="Dinner", tags=["vegetarian", "pasta", "freezer-friendly"],
         desc="A deeply savory mushroom sauce built on tomato paste and red wine, spooned over wide ribbons of pappardelle.",
         yield_="4 servings", prep="PT15M", cook="PT30M", total="PT45M",
         ing=["500 g cremini mushrooms, sliced", "2 tbsp olive oil", "1 onion, finely diced", "3 cloves garlic, minced", "2 tbsp tomato paste", "120 ml dry red wine", "400 g canned crushed tomatoes", "350 g pappardelle", "Parmesan and parsley, to serve"],
         steps=["Sear the mushrooms in batches in a wide pan until deeply browned, then set aside.", "Soften the onion in the same pan, then add garlic and tomato paste and cook until brick red.", "Deglaze with the wine, add the tomatoes and the mushrooms, and simmer for 20 minutes.", "Cook the pappardelle in well-salted water, reserving a mug of pasta water.", "Toss the pasta with the ragu, loosening with pasta water. Finish with Parmesan and parsley."]),
    dict(key="ricotta-pancakes", name="Lemon Ricotta Pancakes", cat="Breakfast", tags=["vegetarian", "weekend"],
         desc="Tall, tender pancakes with lemon zest and whipped ricotta. Best eaten straight from the pan.",
         yield_="12 pancakes", prep="PT10M", cook="PT15M", total="PT25M",
         ing=["250 g ricotta", "3 eggs, separated", "120 g flour", "2 tbsp sugar", "1 lemon, zested", "1 tsp baking powder", "Butter, for the pan", "Berries and maple syrup, to serve"],
         steps=["Whisk the ricotta, yolks, lemon zest and sugar until smooth, then fold in the flour and baking powder.", "Whip the whites to soft peaks and fold them in gently.", "Cook spoonfuls in a buttered pan over medium heat until golden on both sides.", "Serve stacked, with berries and syrup."]),
    dict(key="roast-chicken", name="Roast Chicken with Fennel and Citrus", cat="Dinner", tags=["gluten-free", "sunday-roast"],
         desc="A crisp-skinned bird roasted over caramelised fennel and orange, with pan juices that make their own sauce.",
         yield_="4 servings", prep="PT20M", cook="PT1H20M", total="PT1H40M",
         ing=["1.8 kg whole chicken", "2 fennel bulbs, wedged", "2 oranges, sliced", "1 head garlic, halved", "4 tbsp olive oil", "Flaky salt and black pepper", "A handful of thyme"],
         steps=["Salt the chicken generously and leave uncovered in the fridge for at least four hours.", "Heat the oven to 220 C. Toss the fennel, oranges and garlic in oil in a roasting tin.", "Sit the chicken on top, drizzle with oil and roast for 20 minutes.", "Lower to 180 C and roast for a further 50 to 60 minutes, until the juices run clear.", "Rest for 15 minutes before carving."]),
    dict(key="miso-salmon", name="Miso Butter Salmon", cat="Dinner", tags=["quick", "pescatarian"],
         desc="Salmon glazed with white miso and butter, then broiled until the edges blister.",
         yield_="2 servings", prep="PT5M", cook="PT10M", total="PT15M",
         ing=["2 salmon fillets", "2 tbsp white miso", "1 tbsp butter, softened", "1 tsp honey", "1 tsp rice vinegar", "Sliced scallions and sesame seeds"],
         steps=["Mash the miso, butter, honey and vinegar into a paste.", "Spread over the salmon and rest for ten minutes.", "Broil for 8 to 10 minutes until caramelised. Scatter with scallions and sesame."]),
    dict(key="chickpea-stew", name="Harissa Chickpea Stew", cat="Dinner", tags=["vegan", "one-pot", "freezer-friendly"],
         desc="A warming one-pot stew of chickpeas and tomatoes with harissa, finished with lemon and herbs.",
         yield_="6 servings", prep="PT10M", cook="PT35M", total="PT45M",
         ing=["2 x 400 g cans chickpeas, drained", "1 onion, sliced", "3 tbsp harissa paste", "400 g canned tomatoes", "500 ml vegetable stock", "200 g spinach", "1 lemon, juiced", "Coriander, to serve"],
         steps=["Soften the onion in oil, then stir in the harissa for a minute.", "Add the tomatoes, stock and chickpeas and simmer for 25 minutes.", "Stir in the spinach until wilted, then finish with lemon juice and coriander."]),
    dict(key="apple-galette", name="Brown Butter Apple Galette", cat="Dessert", tags=["vegetarian", "baking"],
         desc="Rustic free-form tart with a flaky crust, brown butter and thinly sliced apples.",
         yield_="8 slices", prep="PT30M", cook="PT45M", total="PT1H15M",
         ing=["1 batch all-butter pie dough", "4 apples, thinly sliced", "50 g brown butter", "3 tbsp sugar", "1 tsp cinnamon", "1 egg, beaten", "Coarse sugar, for sprinkling"],
         steps=["Roll the dough into a rough 30 cm round and move it to a lined tray.", "Toss the apples with brown butter, sugar and cinnamon and arrange in the centre, leaving a 5 cm border.", "Fold the edges over, brush with egg and sprinkle with sugar.", "Bake at 200 C for 40 to 45 minutes, until deeply golden."]),
    dict(key="grain-bowl", name="Green Goddess Grain Bowl", cat="Lunch", tags=["vegetarian", "meal-prep"],
         desc="Farro, roasted squash, crunchy greens and a bright herb dressing. Keeps well for lunches.",
         yield_="4 servings", prep="PT20M", cook="PT25M", total="PT45M",
         ing=["200 g farro", "1 small butternut squash, cubed", "2 cups kale, shredded", "1 avocado", "Pumpkin seeds", "For the dressing: herbs, yoghurt, lemon, anchovy, garlic"],
         steps=["Cook the farro until tender and drain.", "Roast the squash at 210 C for 25 minutes.", "Blend the dressing ingredients until smooth.", "Assemble the bowls and finish with seeds and extra herbs."]),
    dict(key="short-ribs", name="Slow-Braised Short Ribs", cat="Dinner", tags=["sunday-roast", "make-ahead"],
         desc="Bone-in short ribs braised in red wine and stock until they fall from the bone.",
         yield_="6 servings", prep="PT25M", cook="PT3H30M", total="PT3H55M",
         ing=["2 kg bone-in short ribs", "2 carrots, chopped", "2 onions, chopped", "1 bottle red wine", "500 ml beef stock", "3 tbsp tomato paste", "Rosemary and bay leaves"],
         steps=["Season and sear the ribs hard on all sides, then remove.", "Cook the vegetables with the tomato paste, then add the wine and reduce by half.", "Return the ribs, add stock and herbs, cover and braise at 160 C for 3 hours.", "Skim the fat, reduce the sauce, and serve over mash."]),
]

cats, tags = {}, {}
slugs = {}
for r in RECIPES:
    if r["cat"] not in cats:
        cats[r["cat"]] = ensure("/api/organizers/categories", r["cat"])
    for t in r["tags"]:
        if t not in tags:
            tags[t] = ensure("/api/organizers/tags", t)

for r in RECIPES:
    slug = c.post("/api/recipes", json={"name": r["name"]}).json()
    full = c.get(f"/api/recipes/{slug}").json()
    full["description"] = r["desc"]
    full["recipeYield"] = r["yield_"]
    full["prepTime"], full["performTime"], full["totalTime"] = r["prep"], r["cook"], r["total"]
    full["recipeCategory"] = [cats[r["cat"]]]
    full["tags"] = [tags[t] for t in r["tags"]]
    full["recipeIngredient"] = [{"quantity": 1, "unit": None, "food": None, "note": i, "title": None, "originalText": i, "disableAmount": True, "display": i} for i in r["ing"]]
    full["recipeInstructions"] = [{"title": "", "text": s, "summary": ""} for s in r["steps"]]
    full["settings"] = {**full.get("settings", {}), "public": True, "showNutrition": False}
    resp = c.put(f"/api/recipes/{slug}", json=full)
    if resp.status_code >= 300:
        print("PUT failed", slug, resp.status_code, resp.text[:300]); sys.exit(1)
    with open(f"{IMG}/{r['key']}.jpg", "rb") as f:
        ir = c.put(f"/api/recipes/{slug}/image", files={"image": (f"{r['key']}.jpg", f, "image/jpeg")}, data={"extension": "jpg"})
        if ir.status_code >= 300:
            print("image failed", slug, ir.status_code, ir.text[:200])
    slugs[r["key"]] = (slug, full["id"])
    print("created", slug)

# favourites / ratings
me = c.get("/api/users/self").json()
for key in ("mushroom-ragu", "chickpea-stew", "apple-galette"):
    c.post(f"/api/users/{me['id']}/favorites/{slugs[key][0]}")
for key, rating in (("mushroom-ragu", 5), ("roast-chicken", 4), ("miso-salmon", 5), ("apple-galette", 4)):
    c.post(f"/api/users/{me['id']}/ratings/{slugs[key][0]}", json={"rating": rating, "isFavorite": key != "roast-chicken"})

# meal plan for this week
today = dt.date(2026, 12, 20)
monday = today + dt.timedelta(days=(7 - today.weekday()) % 7 or 7)
plan = [(0, "dinner", "mushroom-ragu"), (1, "dinner", "miso-salmon"), (2, "dinner", "chickpea-stew"), (3, "lunch", "grain-bowl"),
        (3, "dinner", "roast-chicken"), (4, "breakfast", "ricotta-pancakes"), (5, "dinner", "short-ribs"), (6, "dessert", "apple-galette")]
for off, typ, key in plan:
    d = (monday + dt.timedelta(days=off)).isoformat()
    resp = c.post("/api/households/mealplans", json={"date": d, "entryType": typ, "title": "", "text": "", "recipeId": slugs[key][1]})
    if resp.status_code >= 300:
        print("mealplan", resp.status_code, resp.text[:200])

# shopping list
sl = c.post("/api/households/shopping/lists", json={"name": "Weekend shop"}).json()
items = [("Cremini mushrooms", 500, "g", False), ("Pappardelle", 350, "g", False), ("Fennel bulbs", 2, "", False), ("Oranges", 3, "", True), ("Whole chicken", 1, "", True),
         ("Salmon fillets", 2, "", False), ("White miso", 1, "tub", False), ("Spinach", 200, "g", True), ("Ricotta", 250, "g", False), ("Lemons", 4, "", False)]
for note, qty, unit, checked in items:
    c.post("/api/households/shopping/items", json={"shoppingListId": sl["id"], "note": f"{note}" + (f" ({qty} {unit})" if unit else ""), "quantity": 1 if not unit else 1, "checked": checked})

# cookbook
cb = c.post("/api/households/cookbooks", json={"name": "Weeknight dinners", "description": "Fast, reliable, nothing fussy", "public": True, "queryFilterString": f'tags.name IN ["quick", "vegetarian"]'})
print("cookbook", cb.status_code)
json.dump({"slugs": {k: v[0] for k, v in slugs.items()}, "list": sl["id"]}, open(Path(__file__).with_name("seed.json"), "w"))
print("shopping list", sl["id"])
