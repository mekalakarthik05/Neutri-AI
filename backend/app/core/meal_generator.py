"""
NutriAI Meal Generator
AI is called WITH real data pre-loaded — not asking AI to guess
This is the key architectural decision that makes recommendations trustworthy

Enhanced: Gemini API support, exact nutrient gap injection for unique outputs
"""
import json


def build_grounded_prompt(analysis: dict) -> str:
    """
    Build a prompt that feeds AI our pre-analysed REAL data
    AI reasons over data — it doesn't generate data from memory

    Key: Inject exact nutrient gaps to ensure different inputs → different outputs
    """
    profile   = analysis["user_profile"]
    calories  = analysis["calorie_data"]
    blood     = analysis["blood_analysis"]
    def_foods = analysis["deficiency_foods"]
    confidence = analysis["confidence"]
    severity   = analysis.get("severity_levels", {})

    # Build detailed deficiency lines with EXACT gap percentages
    deficiency_lines = []
    for marker, data in def_foods.items():
        top_foods = list(data["foods"].keys())[:3]
        sev = severity.get(marker, {})
        gap_str = f"GAP={sev.get('gap_percent', '?')}%"
        sev_label = sev.get('label', 'Unknown')
        deficiency_lines.append(
            f"- {marker.replace('_',' ').title()}: "
            f"VALUE={data['deficiency']['value']}, "
            f"STATUS={data['deficiency']['status'].upper()}, "
            f"SEVERITY={sev_label}, {gap_str}, "
            f"PRIORITY={data['priority']}, BEST FOODS={', '.join(top_foods)}"
        )

    deficiency_text = "\n".join(deficiency_lines) if deficiency_lines else "No significant deficiencies detected."

    # Gender + age specific context for unique outputs
    age = profile.get('age', 25)
    gender = profile.get('gender', 'male')
    weight = profile.get('weight', 70)

    prompt = f"""You are NutriAI, a clinical nutrition assistant. You MUST base ALL recommendations on the pre-analysed medical data below. Do NOT use general knowledge alone — reason over the specific data provided.

=== USER PROFILE ===
Age: {age} | Gender: {gender} | Weight: {weight}kg | Height: {profile.get('height')}cm
BMI: {calories.get('bmi', 'N/A')} | Goal: {calories['goal'].upper()} | Diet: {profile.get('diet_type','vegetarian')} | Activity: {profile.get('activity_level','moderate')}
Allergies: {profile.get('allergies','None')} | Medical conditions: {profile.get('conditions','None')}

=== CALORIE TARGETS (Mifflin-St Jeor + ICMR) ===
BMR: {calories['bmr']} kcal | TDEE: {calories['tdee']} kcal | TARGET: {calories['target_calories']} kcal/day
Protein: {calories['macros']['protein_g']}g | Carbs: {calories['macros']['carbs_g']}g | Fat: {calories['macros']['fat_g']}g
Meal split → Breakfast: {calories['meal_split']['breakfast']} kcal | Lunch: {calories['meal_split']['lunch']} kcal | Dinner: {calories['meal_split']['dinner']} kcal | Snacks: {calories['meal_split']['snacks']} kcal

=== BLOOD ANALYSIS vs WHO REFERENCE RANGES ===
{deficiency_text}

=== DATA CONFIDENCE: {confidence['score']}% ({confidence['level']}) ===
Sources: {', '.join(confidence['data_sources'])}

=== YOUR TASK ===
Generate a complete, personalised daily meal plan in this EXACT JSON format. Each food must be chosen to address the deficiencies above AND hit the calorie targets. Explain WHY each food was chosen (reference the SPECIFIC deficiency, gap %, or goal).

CRITICAL: The meal plan MUST be unique to THIS user's exact data. Reference their specific values, gaps, and targets. Do NOT generate generic plans.

{{
  "meals": {{
    "breakfast": {{
      "name": "meal name",
      "items": [
        {{
          "food": "food name",
          "quantity": "amount with unit",
          "calories": 000,
          "protein_g": 0.0,
          "carbs_g": 0.0,
          "fat_g": 0.0,
          "key_nutrients": ["nutrient1", "nutrient2"],
          "why_chosen": "specific reason referencing deficiency or goal with exact values"
        }}
      ],
      "total_calories": 000,
      "why_this_meal": "overall meal reasoning referencing specific data"
    }},
    "lunch": {{ same structure }},
    "dinner": {{ same structure }},
    "snacks": {{ same structure }}
  }},
  "foods_to_avoid": [
    {{"food": "name", "reason": "specific medical/nutritional reason"}}
  ],
  "weekly_variation_tip": "brief tip for rotating foods across the week",
  "critical_warnings": []
}}

IMPORTANT: Only use foods appropriate for {profile.get('diet_type','vegetarian')} diet. Reference Indian foods. Be specific with quantities (grams/cups/pieces). Every 'why_chosen' must reference the actual blood data or calorie target — not generic advice."""

    return prompt


def get_demo_meal_plan(analysis: dict) -> dict:
    """Demo meal plan when no API key is set — uses real analysis data"""
    cals = analysis["calorie_data"]
    defs = analysis["blood_analysis"]["deficiencies"]

    # Customize based on actual deficiencies
    def_markers = [d["marker"] for d in defs]
    has_iron_issue = any(m in def_markers for m in ["hemoglobin", "iron_ferritin"])
    has_vitd_issue = "vitamin_d" in def_markers
    has_sugar_issue = "blood_sugar_fasting" in def_markers

    # Build breakfast based on actual deficiencies
    breakfast_items = []
    if has_iron_issue:
        breakfast_items.append(
            {"food": "Oats porridge with jaggery", "quantity": "1 cup (80g)", "calories": 310,
             "protein_g": 11, "carbs_g": 53, "fat_g": 5,
             "key_nutrients": ["iron", "fiber", "B vitamins"],
             "why_chosen": f"Iron-rich oats + jaggery (11mg iron/100g) directly targets your iron deficiency"})
    else:
        breakfast_items.append(
            {"food": "Moong dal chilla", "quantity": "2 pieces", "calories": 280,
             "protein_g": 14, "carbs_g": 35, "fat_g": 8,
             "key_nutrients": ["protein", "fiber", "folate"],
             "why_chosen": f"High protein start to hit your {cals['macros']['protein_g']}g daily target"})

    if has_vitd_issue:
        breakfast_items.append(
            {"food": "Boiled eggs", "quantity": "2 eggs", "calories": 155,
             "protein_g": 13, "carbs_g": 1, "fat_g": 11,
             "key_nutrients": ["Vitamin D", "B12", "complete protein"],
             "why_chosen": "Best natural D3 source — directly addresses your Vitamin D gap"})

    breakfast_items.append(
        {"food": "Amla juice", "quantity": "30ml + water", "calories": 20,
         "protein_g": 0, "carbs_g": 5, "fat_g": 0,
         "key_nutrients": ["Vitamin C", "antioxidants"],
         "why_chosen": "Vitamin C triples iron absorption — critical for your nutrient uptake"})

    # Build lunch based on deficiencies
    curry_why = (
        "Double iron source (rajma + spinach) targeting your anaemia risk"
        if has_iron_issue
        else "High protein legume to reach {}g target".format(cals["macros"]["protein_g"])
    )
    grain_why = (
        "Lower GI (50) than white rice — controls blood sugar spikes"
        if has_sugar_issue
        else "Complex carbs for {}g daily target".format(cals["macros"]["carbs_g"])
    )
    lunch_items = [
        {"food": "Palak rajma curry" if has_iron_issue else "Chana masala",
         "quantity": "1 cup (200g)", "calories": 185,
         "protein_g": 12, "carbs_g": 28, "fat_g": 4,
         "key_nutrients": ["iron", "protein", "fiber"],
         "why_chosen": curry_why},
        {"food": "Brown rice" if has_sugar_issue else "Roti (2 pieces)",
         "quantity": "1 cup cooked" if has_sugar_issue else "2 medium",
         "calories": 216 if has_sugar_issue else 240,
         "protein_g": 5, "carbs_g": 45, "fat_g": 2,
         "key_nutrients": ["complex carbs", "B vitamins"],
         "why_chosen": grain_why},
        {"food": "Curd (homemade)", "quantity": "100g", "calories": 61,
         "protein_g": 3.5, "carbs_g": 5, "fat_g": 3,
         "key_nutrients": ["B12", "calcium", "probiotics"],
         "why_chosen": "Fermented dairy = best B12 absorption. Supports gut health."}
    ]

    dinner_items = [
        {"food": "Moong dal khichdi", "quantity": "1.5 cups (250g)", "calories": 220,
         "protein_g": 12, "carbs_g": 38, "fat_g": 3,
         "key_nutrients": ["protein", "iron", "easy digestion"],
         "why_chosen": f"Light digestible protein hitting {round(cals['meal_split']['dinner'])} kcal dinner target"},
        {"food": "Sauteed vegetables", "quantity": "1 cup mixed (150g)", "calories": 75,
         "protein_g": 3, "carbs_g": 12, "fat_g": 2,
         "key_nutrients": ["fiber", "micronutrients"],
         "why_chosen": f"Low calorie density fills dinner slot within {cals['target_calories']} kcal/day limit"}
    ]

    snack_items = [
        {"food": "Pumpkin seeds", "quantity": "30g", "calories": 168,
         "protein_g": 9, "carbs_g": 5, "fat_g": 14,
         "key_nutrients": ["iron 2.6mg", "zinc", "magnesium"],
         "why_chosen": "Highest plant iron per gram — snack that directly addresses nutrient gaps"}
    ]

    # Customize avoidance list based on deficiencies
    avoid_list = []
    if has_iron_issue:
        avoid_list.append({"food": "Tea/coffee with meals",
                           "reason": "Tannins block iron absorption by up to 60% — wait 1 hour after meals"})
    if has_sugar_issue:
        avoid_list.append({"food": "White rice & maida products",
                           "reason": "High glycemic index causes blood sugar spikes — use brown rice/millets"})
    else:
        avoid_list.append({"food": "White rice (daily)",
                           "reason": "High GI — replace with brown rice or millets for better blood sugar control"})

    return {
        "meals": {
            "breakfast": {
                "name": f"{'Iron-boost' if has_iron_issue else 'Protein-rich'} morning plate",
                "items": breakfast_items,
                "total_calories": cals["meal_split"]["breakfast"],
                "why_this_meal": f"Targets {'iron absorption + Vitamin D' if has_iron_issue else 'protein + sustained energy'} for your specific needs"
            },
            "lunch": {
                "name": f"{'Iron-rich dal-sabzi' if has_iron_issue else 'Balanced protein'} thali",
                "items": lunch_items,
                "total_calories": cals["meal_split"]["lunch"],
                "why_this_meal": f"Maximises nutrient intake, hits {cals['macros']['protein_g']}g protein target"
            },
            "dinner": {
                "name": "Light protein dinner",
                "items": dinner_items,
                "total_calories": cals["meal_split"]["dinner"],
                "why_this_meal": "Light dinner aids sleep quality and keeps within daily calorie target"
            },
            "snacks": {
                "name": "Nutrient-dense snacks",
                "items": snack_items,
                "total_calories": cals["meal_split"]["snacks"],
                "why_this_meal": "Bridges meal gap with targeted nutrients"
            }
        },
        "foods_to_avoid": avoid_list,
        "weekly_variation_tip": "Rotate between rajma, chana, moong, and masoor dal across the week for a complete amino acid profile",
        "critical_warnings": [],
        "generated_from": "demo_data",
        "confidence": analysis["confidence"],
        "calorie_targets": cals
    }
