"""
NutriAI — Action Plan Generator
Creates a prioritised, concrete, time-bound 30-day action plan
tailored to the user's deficiencies, goal, and lifestyle.

Design:
  - Week 1 = immediate/easy wins
  - Week 2-3 = habit building
  - Week 4 = tracking and adjustment
"""


_DEFICIENCY_ACTIONS = {
    "hemoglobin": [
        {"week": 1, "action": "Add 30g pumpkin seeds as daily snack", "why": "8.8mg iron per 100g — highest plant iron source", "impact": "HIGH"},
        {"week": 1, "action": "Drink 30ml amla juice before meals", "why": "Vitamin C triples iron absorption from food", "impact": "HIGH"},
        {"week": 1, "action": "Stop tea/coffee for 1 hour after meals", "why": "Tannins block up to 60% of iron absorption", "impact": "HIGH"},
        {"week": 2, "action": "Switch to palak rajma 4x/week for lunch", "why": "5.2mg iron per cup — most bioavailable plant source", "impact": "MEDIUM"},
        {"week": 3, "action": "Get full blood count re-test", "why": "Track Hb improvement after dietary changes", "impact": "MEDIUM"},
    ],
    "vitamin_d": [
        {"week": 1, "action": "15-20 min morning sunlight (9-11am)", "why": "Body synthesises Vit D3 — no supplement can match sunlight efficiency", "impact": "HIGH"},
        {"week": 1, "action": "Add 2 boiled eggs to breakfast daily", "why": "Best dietary Vit D3 source — 44 IU per egg", "impact": "HIGH"},
        {"week": 2, "action": "Include sun-dried mushrooms in cooking", "why": "UV-exposed mushrooms are the only plant Vit D source", "impact": "MEDIUM"},
        {"week": 2, "action": "Consider Vit D3 + K2 supplement (consult doctor)", "why": "Dietary sources alone rarely raise D levels sufficiently", "impact": "HIGH"},
        {"week": 4, "action": "Re-test Vit D levels", "why": "Assess improvement — target > 30 ng/mL", "impact": "MEDIUM"},
    ],
    "vitamin_b12": [
        {"week": 1, "action": "Eat 100g curd daily", "why": "Best vegetarian B12 source — fermented dairy is highly bioavailable", "impact": "HIGH"},
        {"week": 1, "action": "Include 80g paneer 3x/week", "why": "B12 + calcium + protein in one food", "impact": "MEDIUM"},
        {"week": 2, "action": "Consider sublingual B12 supplement (consult doctor)", "why": "Sublingual bypasses gut absorption issues — most effective for severe deficiency", "impact": "HIGH"},
        {"week": 3, "action": "Add fermented foods: idli, dosa, kimchi", "why": "Bacterial fermentation creates B12 — increases bioavailability", "impact": "MEDIUM"},
    ],
    "blood_sugar_fasting": [
        {"week": 1, "action": "30-min walk after every major meal", "why": "Post-meal walking reduces blood glucose by 20-30% immediately", "impact": "HIGH"},
        {"week": 1, "action": "Replace white rice with brown rice or millet", "why": "Lower glycemic index prevents blood sugar spikes", "impact": "HIGH"},
        {"week": 1, "action": "Soak 1 tsp methi seeds overnight, drink water in morning", "why": "Fenugreek reduces fasting glucose by up to 13% in studies", "impact": "HIGH"},
        {"week": 2, "action": "Eat in this order: vegetables → protein → carbs", "why": "Food sequence reduces post-meal glucose spike by 37%", "impact": "MEDIUM"},
        {"week": 4, "action": "Retest fasting glucose", "why": "Assess diet and lifestyle impact — target < 100 mg/dL", "impact": "HIGH"},
    ],
    "total_cholesterol": [
        {"week": 1, "action": "Eat 1 cup oats every morning", "why": "Beta-glucan in oats reduces LDL by 5-10% in 6 weeks", "impact": "HIGH"},
        {"week": 1, "action": "Add 4 walnut halves to daily diet", "why": "Omega-3 ALA in walnuts lowers LDL cholesterol", "impact": "MEDIUM"},
        {"week": 2, "action": "Eliminate trans fats (packaged snacks, bakery items)", "why": "Trans fats raise LDL AND lower HDL simultaneously", "impact": "HIGH"},
        {"week": 2, "action": "Add 2 flaxseeds tbsp to curd/smoothie daily", "why": "Lignans in flaxseeds reduce total cholesterol and LDL", "impact": "MEDIUM"},
    ],
    "iron_ferritin": [
        {"week": 1, "action": "Eat dates (5/day) + pumpkin seeds (30g)", "why": "Combined iron source with natural sugars for absorption", "impact": "HIGH"},
        {"week": 1, "action": "Cook in cast iron pan", "why": "Leaches iron into food — proven to increase dietary iron", "impact": "MEDIUM"},
        {"week": 2, "action": "Avoid calcium-rich foods with iron-rich meals", "why": "Calcium competes with iron for absorption", "impact": "MEDIUM"},
    ],
}

_GOAL_ACTIONS = {
    "slim": [
        {"week": 1, "action": "Log every meal — even snacks", "why": "Tracking alone causes 15-20% reduction in calorie intake on average", "impact": "HIGH"},
        {"week": 1, "action": "Drink 500ml water before each meal", "why": "Reduces meal calorie intake by 13% on average", "impact": "MEDIUM"},
        {"week": 2, "action": "Implement a 12:12 intermittent fasting window", "why": "Simple, sustainable — reduces nightly calorie window", "impact": "MEDIUM"},
    ],
    "bulk": [
        {"week": 1, "action": "Add 1 protein shake post-workout", "why": "Maximises muscle protein synthesis window (30-60min post exercise)", "impact": "HIGH"},
        {"week": 1, "action": "Eat 5-6 smaller meals throughout the day", "why": "Maintains positive nitrogen balance for muscle growth", "impact": "MEDIUM"},
    ],
    "moderate": [
        {"week": 1, "action": "Track calorie intake 5 out of 7 days", "why": "Consistency of tracking is more important than perfection", "impact": "MEDIUM"},
    ],
    "tracking": [
        {"week": 1, "action": "Set a consistent weigh-in time (morning before breakfast)", "why": "Consistent timing removes water weight fluctuation noise", "impact": "MEDIUM"},
    ],
}

_UNIVERSAL_ACTIONS = [
    {"week": 1, "action": "Sleep 7-8 hours consistently", "why": "Sleep regulates ghrelin/leptin — poor sleep increases hunger by 24%", "impact": "HIGH"},
    {"week": 1, "action": "Drink 2.5-3L water daily", "why": "All metabolic and nutrient transport processes require adequate hydration", "impact": "MEDIUM"},
    {"week": 2, "action": "Schedule a full blood panel retest in 6 weeks", "why": "Track improvement and adjust plan — nutrition changes show in blood in 4-8 weeks", "impact": "HIGH"},
]


def generate_action_plan(deficiencies: list, goal: str, user_profile: dict) -> dict:
    """
    Generate a prioritised 30-day action plan.

    Returns:
        {
            week_1: list of {action, why, impact},
            week_2: list,
            week_3_4: list,
            priority_count: {HIGH:int, MEDIUM:int},
            headline: str,
        }
    """
    weeks = {1: [], 2: [], 3: [], 4: []}

    # Deficiency-specific actions
    for d in deficiencies:
        marker = d.get("marker", "")
        priority = d.get("priority", "LOW")
        if marker in _DEFICIENCY_ACTIONS:
            for action in _DEFICIENCY_ACTIONS[marker]:
                # HIGH priority deficiencies get all weeks; MEDIUM get week 1-2
                if priority == "LOW" and action["week"] > 2:
                    continue
                weeks[action["week"]].append({
                    "action":   action["action"],
                    "why":      action["why"],
                    "impact":   action["impact"],
                    "category": marker.replace("_", " ").title(),
                })

    # Goal-specific actions
    goal_actions = _GOAL_ACTIONS.get(goal, _GOAL_ACTIONS.get("moderate", []))
    for a in goal_actions:
        weeks[a["week"]].append({
            "action": a["action"], "why": a["why"],
            "impact": a["impact"], "category": "Goal",
        })

    # Universal actions for everyone
    for a in _UNIVERSAL_ACTIONS:
        weeks[a["week"]].append({
            "action": a["action"], "why": a["why"],
            "impact": a["impact"], "category": "Foundational",
        })

    # Count priorities
    all_actions = [a for week in weeks.values() for a in week]
    high_count  = sum(1 for a in all_actions if a["impact"] == "HIGH")
    med_count   = sum(1 for a in all_actions if a["impact"] == "MEDIUM")

    # Headline
    if not deficiencies:
        headline = "Your baseline is good. Focus on maintenance and prevention."
    elif high_count >= 5:
        headline = f"Critical: {high_count} HIGH-impact actions needed in Week 1. Start today."
    elif high_count > 0:
        headline = f"{high_count} priority actions identified. Consistent execution over 30 days will show measurable change."
    else:
        headline = "Moderate adjustments needed. 30 days of consistent action will show visible improvement."

    return {
        "week_1":   sorted(weeks[1], key=lambda x: 0 if x["impact"] == "HIGH" else 1)[:6],
        "week_2":   sorted(weeks[2], key=lambda x: 0 if x["impact"] == "HIGH" else 1)[:4],
        "week_3_4": sorted(weeks[3] + weeks[4], key=lambda x: 0 if x["impact"] == "HIGH" else 1)[:3],
        "priority_count": {"HIGH": high_count, "MEDIUM": med_count},
        "headline": headline,
        "total_actions": len(all_actions),
    }
