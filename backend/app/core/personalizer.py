"""
NutriAI — Personalization Engine
Generates budget-aware, deficiency-targeted Indian meal plans
without AI dependency (pure logic, deterministic).

Key logic:
  - Filter food options by diet_type (veg / non_veg / eggetarian / vegan)
  - Prioritise foods that address detected deficiencies
  - Keep total daily cost within budget
  - Split budget: breakfast 25% / lunch 35% / dinner 30% / snacks 10%
"""

# ── Food database with cost (INR), calories, macros, nutrients ─
# Prices are approximate mid-2024 Indian retail/homecooked costs
_FOODS = [
    # ─ Breakfast options ──────────────────────────────────────
    {"name": "Oats porridge",         "diet": ["veg","eggetarian","vegan","non_veg"],
     "cost_inr": 12, "calories": 297, "protein_g": 11, "carbs_g": 51, "fat_g": 5,
     "meal": "breakfast", "addresses": ["hemoglobin", "iron_ferritin"],
     "qty": "1 cup (80g)", "note": "Beta-glucan + iron"},

    {"name": "Boiled eggs (2)",        "diet": ["eggetarian","non_veg"],
     "cost_inr": 20, "calories": 155, "protein_g": 13, "carbs_g": 1, "fat_g": 11,
     "meal": "breakfast", "addresses": ["vitamin_d", "vitamin_b12"],
     "qty": "2 eggs", "note": "Best natural Vit D3 + B12"},

    {"name": "Paneer bhurji",          "diet": ["veg","eggetarian"],
     "cost_inr": 35, "calories": 180, "protein_g": 14, "carbs_g": 4, "fat_g": 12,
     "meal": "breakfast", "addresses": ["vitamin_b12", "calcium"],
     "qty": "80g paneer", "note": "B12 + calcium rich"},

    {"name": "Moong dal chilla",       "diet": ["veg","eggetarian","vegan","non_veg"],
     "cost_inr": 15, "calories": 140, "protein_g": 9, "carbs_g": 22, "fat_g": 2,
     "meal": "breakfast", "addresses": ["hemoglobin", "iron_ferritin"],
     "qty": "2 chillas", "note": "Iron + protein, low GI"},

    {"name": "Banana + peanut butter", "diet": ["veg","eggetarian","vegan","non_veg"],
     "cost_inr": 18, "calories": 230, "protein_g": 7, "carbs_g": 32, "fat_g": 9,
     "meal": "breakfast", "addresses": [],
     "qty": "1 banana + 1 tbsp PB", "note": "Energy + healthy fats"},

    {"name": "Amla juice",             "diet": ["veg","eggetarian","vegan","non_veg"],
     "cost_inr": 5, "calories": 15, "protein_g": 0, "carbs_g": 4, "fat_g": 0,
     "meal": "breakfast", "addresses": ["hemoglobin", "iron_ferritin"],
     "qty": "30ml diluted", "note": "Vit C triples iron absorption"},

    # ─ Lunch options ──────────────────────────────────────────
    {"name": "Palak rajma",            "diet": ["veg","eggetarian","vegan","non_veg"],
     "cost_inr": 30, "calories": 185, "protein_g": 12, "carbs_g": 28, "fat_g": 4,
     "meal": "lunch", "addresses": ["hemoglobin", "iron_ferritin"],
     "qty": "1 cup (200g)", "note": "5.2mg iron/cup — highest plant iron"},

    {"name": "Chana masala",           "diet": ["veg","eggetarian","vegan","non_veg"],
     "cost_inr": 22, "calories": 165, "protein_g": 10, "carbs_g": 25, "fat_g": 4,
     "meal": "lunch", "addresses": ["hemoglobin"],
     "qty": "1 cup (180g)", "note": "Iron + protein + fiber"},

    {"name": "Grilled chicken",        "diet": ["non_veg"],
     "cost_inr": 60, "calories": 165, "protein_g": 31, "carbs_g": 0, "fat_g": 4,
     "meal": "lunch", "addresses": ["vitamin_b12", "hemoglobin"],
     "qty": "100g", "note": "Complete protein + B12 + heme iron"},

    {"name": "Brown rice",             "diet": ["veg","eggetarian","vegan","non_veg"],
     "cost_inr": 10, "calories": 216, "protein_g": 5, "carbs_g": 45, "fat_g": 2,
     "meal": "lunch", "addresses": ["blood_sugar_fasting"],
     "qty": "1 cup cooked (180g)", "note": "Low GI vs white rice"},

    {"name": "2 whole wheat rotis",    "diet": ["veg","eggetarian","vegan","non_veg"],
     "cost_inr": 8, "calories": 170, "protein_g": 6, "carbs_g": 34, "fat_g": 2,
     "meal": "lunch", "addresses": [],
     "qty": "2 rotis (60g)", "note": "Whole grain complex carbs"},

    {"name": "Curd (homemade)",        "diet": ["veg","eggetarian"],
     "cost_inr": 10, "calories": 61, "protein_g": 3, "carbs_g": 5, "fat_g": 3,
     "meal": "lunch", "addresses": ["vitamin_b12", "calcium"],
     "qty": "100g", "note": "Probiotic B12 + calcium"},

    # ─ Dinner options ─────────────────────────────────────────
    {"name": "Moong dal khichdi",      "diet": ["veg","eggetarian","vegan","non_veg"],
     "cost_inr": 18, "calories": 220, "protein_g": 12, "carbs_g": 38, "fat_g": 3,
     "meal": "dinner", "addresses": ["hemoglobin"],
     "qty": "1.5 cups (250g)", "note": "Easily digestible, light protein"},

    {"name": "Methi dal",              "diet": ["veg","eggetarian","vegan","non_veg"],
     "cost_inr": 15, "calories": 150, "protein_g": 9, "carbs_g": 22, "fat_g": 3,
     "meal": "dinner", "addresses": ["blood_sugar_fasting"],
     "qty": "1 cup (180g)", "note": "Methi lowers fasting glucose"},

    {"name": "Palak soup",             "diet": ["veg","eggetarian","vegan","non_veg"],
     "cost_inr": 12, "calories": 80, "protein_g": 4, "carbs_g": 10, "fat_g": 2,
     "meal": "dinner", "addresses": ["hemoglobin", "iron_ferritin", "calcium"],
     "qty": "1 bowl (200ml)", "note": "Iron + calcium, very light"},

    {"name": "Sauteed mixed veggies",  "diet": ["veg","eggetarian","vegan","non_veg"],
     "cost_inr": 20, "calories": 75, "protein_g": 3, "carbs_g": 12, "fat_g": 2,
     "meal": "dinner", "addresses": [],
     "qty": "1 cup mixed (150g)", "note": "Low cal density, fiber rich"},

    {"name": "Fish curry (rohu)",      "diet": ["non_veg"],
     "cost_inr": 55, "calories": 150, "protein_g": 22, "carbs_g": 5, "fat_g": 5,
     "meal": "dinner", "addresses": ["vitamin_d", "vitamin_b12"],
     "qty": "100g fish", "note": "Omega-3 + Vit D + B12"},

    # ─ Snacks ─────────────────────────────────────────────────
    {"name": "Pumpkin seeds",          "diet": ["veg","eggetarian","vegan","non_veg"],
     "cost_inr": 15, "calories": 168, "protein_g": 9, "carbs_g": 5, "fat_g": 14,
     "meal": "snacks", "addresses": ["hemoglobin", "iron_ferritin"],
     "qty": "30g", "note": "8.8mg iron/100g — highest plant iron"},

    {"name": "Roasted chana",          "diet": ["veg","eggetarian","vegan","non_veg"],
     "cost_inr": 8, "calories": 120, "protein_g": 7, "carbs_g": 20, "fat_g": 2,
     "meal": "snacks", "addresses": ["hemoglobin"],
     "qty": "40g", "note": "Iron + protein, low GI snack"},

    {"name": "Walnuts",                "diet": ["veg","eggetarian","vegan","non_veg"],
     "cost_inr": 20, "calories": 185, "protein_g": 4, "carbs_g": 4, "fat_g": 18,
     "meal": "snacks", "addresses": ["total_cholesterol"],
     "qty": "30g (4 halves)", "note": "Omega-3 lowers LDL cholesterol"},

    {"name": "Banana",                 "diet": ["veg","eggetarian","vegan","non_veg"],
     "cost_inr": 5, "calories": 89, "protein_g": 1, "carbs_g": 23, "fat_g": 0,
     "meal": "snacks", "addresses": [],
     "qty": "1 medium", "note": "Quick energy, potassium"},
]

# Budget split by meal
_BUDGET_SPLIT = {
    "breakfast": 0.25,
    "lunch":     0.35,
    "dinner":    0.30,
    "snacks":    0.10,
}


def generate_personalized_plan(user_profile: dict, deficiencies: list) -> dict:
    """
    Generate a budget-aware, deficiency-targeted daily meal plan.

    Args:
        user_profile:  dict with diet_type, budget_inr, goal, target_calories
        deficiencies:  list of {marker, status, priority} dicts

    Returns:
        {
            budget_inr:     int,
            diet_type:      str,
            meals:          {breakfast: {...}, lunch: {...}, dinner: {...}, snacks: {...}},
            total_cost_inr: int,
            total_calories: int,
            deficiency_targets: [str],  # which deficiencies this plan addresses
        }
    """
    diet_type  = user_profile.get("diet_type", "vegetarian").lower()
    # Normalise diet label
    if "non" in diet_type or "nonveg" in diet_type:
        diet_type = "non_veg"
    elif "egg" in diet_type:
        diet_type = "eggetarian"
    elif "vegan" in diet_type:
        diet_type = "vegan"
    else:
        diet_type = "veg"

    budget_inr = float(user_profile.get("budget_inr", 150))
    def_markers = {d.get("marker") for d in deficiencies if d.get("status") not in ("normal", "not_provided")}

    plan   = {}
    total_cost  = 0
    total_cals  = 0
    targets_hit = set()

    for meal_type, budget_fraction in _BUDGET_SPLIT.items():
        meal_budget = budget_inr * budget_fraction
        # Filter eligible foods
        eligible = [f for f in _FOODS
                    if f["meal"] == meal_type and diet_type in f["diet"]]

        # Score: prioritise foods that address detected deficiencies
        def _score(f):
            return sum(2 for m in f["addresses"] if m in def_markers) + 1

        eligible.sort(key=_score, reverse=True)

        chosen   = []
        used_cost = 0

        for food in eligible:
            if used_cost + food["cost_inr"] <= meal_budget:
                chosen.append(food)
                used_cost  += food["cost_inr"]
                total_cost += food["cost_inr"]
                total_cals += food["calories"]
                for m in food["addresses"]:
                    if m in def_markers:
                        targets_hit.add(m)
                if len(chosen) >= 3:   # max 3 items per meal
                    break

        items = [
            {
                "food":      c["name"],
                "qty":       c["qty"],
                "calories":  c["calories"],
                "protein_g": c["protein_g"],
                "carbs_g":   c["carbs_g"],
                "fat_g":     c["fat_g"],
                "cost_inr":  c["cost_inr"],
                "note":      c["note"],
            }
            for c in chosen
        ]

        plan[meal_type] = {
            "items":          items,
            "meal_cost_inr":  round(used_cost, 1),
            "meal_calories":  sum(c["calories"] for c in chosen),
            "why":            _meal_summary(meal_type, chosen, def_markers),
        }

    deficiency_labels = [m.replace("_", " ").title() for m in targets_hit]

    return {
        "budget_inr":        budget_inr,
        "diet_type":         diet_type,
        "meals":             plan,
        "total_cost_inr":    round(total_cost, 1),
        "total_calories":    total_cals,
        "within_budget":     total_cost <= budget_inr,
        "deficiency_targets": deficiency_labels,
        "note": (
            f"Plan designed for {diet_type} diet within ₹{budget_inr}/day. "
            f"Addresses: {', '.join(deficiency_labels) or 'general health'}."
        ),
    }


def _meal_summary(meal_type: str, chosen: list, def_markers: set) -> str:
    """Generate a brief why-this-meal summary."""
    addressed = [c["name"] for c in chosen if any(m in def_markers for m in c["addresses"])]
    if addressed:
        return f"{', '.join(addressed)} chosen to address your detected deficiencies."
    defaults = {
        "breakfast": "Balanced morning energy to start your day.",
        "lunch":     "High-protein midday meal for sustained energy.",
        "dinner":    "Light, easily digestible evening meal.",
        "snacks":    "Nutrient-dense snack to bridge meal gaps.",
    }
    return defaults.get(meal_type, "Tailored to your dietary profile.")
