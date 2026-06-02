"""
Deficiency → Food Mapping
Maps each blood marker deficiency to specific Indian foods with nutritional justification
This is the REAL DATA layer — AI uses this, not guesses

Moved from root deficiency_map.py — no logic changes
"""

DEFICIENCY_FOOD_MAP = {
    "iron_low": {
        "priority": "HIGH",
        "foods": {
            "spinach":        {"iron_mg": 2.7,  "calories": 23,  "protein_g": 2.9, "why": "Rich in non-heme iron + Vitamin C for absorption"},
            "rajma":          {"iron_mg": 5.2,  "calories": 127, "protein_g": 8.7, "why": "High iron + protein, staple Indian legume"},
            "masoor_dal":     {"iron_mg": 3.3,  "calories": 116, "protein_g": 9.0, "why": "Easily digestible iron source"},
            "pumpkin_seeds":  {"iron_mg": 8.8,  "calories": 559, "protein_g": 30,  "why": "Highest plant-based iron per 100g"},
            "jaggery":        {"iron_mg": 11.0, "calories": 383, "protein_g": 0.4, "why": "Traditional iron source, better than sugar"},
            "beetroot":       {"iron_mg": 0.8,  "calories": 43,  "protein_g": 1.6, "why": "Iron + folate for red blood cell formation"},
        },
        "avoid": ["tea_with_meals", "coffee", "calcium_supplements_with_iron"],
        "daily_action": "Eat iron-rich food with Vitamin C (lemon/amla) to boost absorption by 3x"
    },
    "vitamin_d_low": {
        "priority": "HIGH",
        "foods": {
            "eggs":           {"vit_d_iu": 82,  "calories": 155, "protein_g": 13,  "why": "Natural Vitamin D + D3 form (most absorbable)"},
            "fortified_milk": {"vit_d_iu": 120, "calories": 61,  "protein_g": 3.2, "why": "D3 fortified, calcium synergy for bone health"},
            "mushrooms":      {"vit_d_iu": 450, "calories": 22,  "protein_g": 3.1, "why": "Sun-dried mushrooms = highest plant D source"},
            "salmon":         {"vit_d_iu": 526, "calories": 208, "protein_g": 20,  "why": "Best natural D3 source if non-vegetarian"},
        },
        "avoid": ["excessive_alcohol", "processed_foods"],
        "daily_action": "15-20 mins morning sunlight (9-11am) — free Vitamin D, no supplement needed"
    },
    "vitamin_b12_low": {
        "priority": "HIGH",
        "foods": {
            "curd":           {"b12_mcg": 0.6, "calories": 61,  "protein_g": 3.5, "why": "Fermented, better absorption than raw milk"},
            "paneer":         {"b12_mcg": 0.7, "calories": 265, "protein_g": 18,  "why": "High B12 + protein, Indian staple"},
            "eggs":           {"b12_mcg": 0.9, "calories": 155, "protein_g": 13,  "why": "Complete B12 + protein package"},
            "fortified_cereal":{"b12_mcg": 6.0, "calories": 370, "protein_g": 8.0, "why": "Highest B12 per serving for vegetarians"},
        },
        "avoid": ["alcohol", "antacids_without_doctor"],
        "daily_action": "Vegetarians: consider B12 supplement — diet alone may not meet requirements"
    },
    "blood_sugar_high": {
        "priority": "CRITICAL",
        "foods": {
            "bitter_gourd":   {"gi": 14,  "calories": 17,  "fiber_g": 2.8, "why": "Lowers blood sugar naturally — proven by studies"},
            "methi_seeds":    {"gi": 25,  "calories": 323, "fiber_g": 24,  "why": "Soluble fiber slows glucose absorption"},
            "oats":           {"gi": 55,  "calories": 389, "fiber_g": 10,  "why": "Beta-glucan fiber controls blood sugar spikes"},
            "brown_rice":     {"gi": 50,  "calories": 216, "fiber_g": 3.5, "why": "Lower GI than white rice, sustained energy"},
            "dal":            {"gi": 25,  "calories": 116, "fiber_g": 8.0, "why": "Low GI protein keeps sugar stable"},
        },
        "avoid": ["white_rice", "maida", "sugar", "fruit_juices", "packaged_snacks"],
        "daily_action": "30-min walk after meals reduces post-meal blood sugar spike by 20-30%"
    },
    "cholesterol_high": {
        "priority": "HIGH",
        "foods": {
            "oats":           {"fiber_g": 10, "calories": 389, "why": "Beta-glucan binds cholesterol in gut"},
            "garlic":         {"allicin": True, "calories": 149, "why": "Allicin shown to reduce LDL cholesterol"},
            "flaxseeds":      {"omega3_g": 22.8, "calories": 534, "why": "Omega-3 + lignans reduce cholesterol"},
            "amla":           {"vit_c_mg": 600, "calories": 44,  "why": "Highest natural Vit C, powerful antioxidant"},
            "walnuts":        {"omega3_g": 9.1, "calories": 654, "why": "ALA omega-3 reduces cardiovascular risk"},
        },
        "avoid": ["saturated_fats", "trans_fats", "red_meat_excess", "full_fat_dairy_excess"],
        "daily_action": "Replace 1 refined snack per day with a handful of walnuts or flaxseed chutney"
    },
    "vitamin_d_normal": {
        "priority": "LOW",
        "foods": {
            "eggs":           {"calories": 155, "protein_g": 13,  "why": "Maintenance dose of Vitamin D"},
            "milk":           {"calories": 61,  "protein_g": 3.2, "why": "Daily dairy keeps D levels stable"},
        },
        "avoid": [],
        "daily_action": "Continue regular sunlight exposure and dairy intake"
    }
}

# Daily healing actions by condition
DAILY_ACTIONS = {
    "weight_loss": [
        {"action": "Morning walk", "duration": "30-45 mins", "benefit": "Burns 200-300 kcal, boosts metabolism"},
        {"action": "Drink water before meals", "duration": "500ml, 30 mins before", "benefit": "Reduces meal portion by 15-20%"},
        {"action": "Sleep 7-8 hours", "duration": "10pm-6am window", "benefit": "Controls hunger hormones ghrelin/leptin"},
        {"action": "No screen 1hr before sleep", "duration": "1 hour", "benefit": "Improves sleep quality, reduces cortisol"},
    ],
    "muscle_gain": [
        {"action": "Resistance training", "duration": "45-60 mins", "benefit": "Triggers muscle protein synthesis"},
        {"action": "Protein within 30 mins post-workout", "duration": "20-30g protein", "benefit": "Maximises muscle recovery window"},
        {"action": "Sleep 8-9 hours", "duration": "Essential for bulking", "benefit": "Growth hormone released during deep sleep"},
        {"action": "Progressive overload", "duration": "Increase weight weekly", "benefit": "Forces muscle adaptation and growth"},
    ],
    "maintenance": [
        {"action": "Daily 20-min walk", "duration": "Any time", "benefit": "Maintains metabolic rate"},
        {"action": "Balanced meals every 4-5 hours", "duration": "3 main + 2 snacks", "benefit": "Stable blood sugar and energy"},
        {"action": "Hydration", "duration": "2.5-3L water/day", "benefit": "All metabolic processes depend on hydration"},
    ],
    "tracking": [
        {"action": "Log every meal", "duration": "After each meal", "benefit": "Awareness of intake patterns"},
        {"action": "Weekly weigh-in", "duration": "Same time, same day", "benefit": "Track weight trends without daily noise"},
        {"action": "Review weekly summary", "duration": "5 mins Sunday", "benefit": "Identify patterns and adjust"},
    ]
}
