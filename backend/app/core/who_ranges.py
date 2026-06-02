"""
WHO Reference Ranges + ICMR Indian RDA Values
Real medical data — this is what makes our confidence score trustworthy

Moved from root who_ranges.py — no logic changes
"""

WHO_BLOOD_RANGES = {
    "hemoglobin": {
        "unit": "g/dL",
        "ranges": {
            "male":   {"deficient": (0, 13.0), "low": (13.0, 13.5), "normal": (13.5, 17.5), "high": (17.5, 99)},
            "female": {"deficient": (0, 11.0), "low": (11.0, 12.0), "normal": (12.0, 15.5), "high": (15.5, 99)}
        },
        "deficiency_risk": "Iron deficiency anaemia",
        "food_fix": ["spinach", "rajma", "lentils", "beetroot", "jaggery", "liver", "pumpkin seeds"]
    },
    "vitamin_d": {
        "unit": "ng/mL",
        "ranges": {
            "all": {"deficient": (0, 20), "insufficient": (20, 30), "normal": (30, 100), "high": (100, 999)}
        },
        "deficiency_risk": "Bone weakness, fatigue, immunity issues",
        "food_fix": ["eggs", "fatty fish", "fortified milk", "mushrooms", "cheese"]
    },
    "vitamin_b12": {
        "unit": "pg/mL",
        "ranges": {
            "all": {"deficient": (0, 200), "low": (200, 300), "normal": (300, 900), "high": (900, 9999)}
        },
        "deficiency_risk": "Nerve damage, fatigue, anaemia",
        "food_fix": ["milk", "curd", "paneer", "eggs", "fish", "fortified cereals"]
    },
    "blood_sugar_fasting": {
        "unit": "mg/dL",
        "ranges": {
            "all": {"low": (0, 70), "normal": (70, 100), "prediabetic": (100, 126), "diabetic": (126, 999)}
        },
        "deficiency_risk": "Diabetes / hypoglycaemia risk",
        "food_fix": ["bitter gourd", "methi", "oats", "brown rice", "green vegetables"]
    },
    "total_cholesterol": {
        "unit": "mg/dL",
        "ranges": {
            "all": {"optimal": (0, 200), "borderline": (200, 240), "high": (240, 999)}
        },
        "deficiency_risk": "Cardiovascular disease risk",
        "food_fix": ["oats", "flaxseeds", "garlic", "amla", "olive oil", "walnuts"]
    },
    "iron_ferritin": {
        "unit": "ng/mL",
        "ranges": {
            "male":   {"deficient": (0, 24), "low": (24, 40), "normal": (40, 300), "high": (300, 9999)},
            "female": {"deficient": (0, 12), "low": (12, 20), "normal": (20, 150), "high": (150, 9999)}
        },
        "deficiency_risk": "Iron deficiency, fatigue, poor immunity",
        "food_fix": ["spinach", "lentils", "tofu", "pumpkin seeds", "quinoa", "dark chocolate"]
    },
    "tsh_thyroid": {
        "unit": "mIU/L",
        "ranges": {
            "all": {"low": (0, 0.4), "normal": (0.4, 4.0), "high": (4.0, 99)}
        },
        "deficiency_risk": "Hypothyroidism / Hyperthyroidism",
        "food_fix": ["iodised salt", "seafood", "dairy", "eggs"]
    },
    "calcium": {
        "unit": "mg/dL",
        "ranges": {
            "all": {"low": (0, 8.5), "normal": (8.5, 10.5), "high": (10.5, 99)}
        },
        "deficiency_risk": "Osteoporosis, muscle cramps",
        "food_fix": ["milk", "curd", "paneer", "ragi", "sesame seeds", "broccoli"]
    }
}

# ICMR Recommended Dietary Allowance for Indians
ICMR_RDA = {
    "calories": {
        "sedentary_male": 2320,
        "sedentary_female": 1900,
        "moderate_male": 2730,
        "moderate_female": 2230,
        "active_male": 3490,
        "active_female": 2850
    },
    "protein_g_per_kg": 0.8,
    "fat_percent_of_calories": {"min": 20, "max": 35},
    "carb_percent_of_calories": {"min": 45, "max": 65},
    "fiber_g": {"male": 38, "female": 25},
    "water_ml": {"male": 3700, "female": 2700},
    "vitamins": {
        "vitamin_c_mg": 40,
        "vitamin_a_mcg": 600,
        "folate_mcg": 200,
        "iron_mg": {"male": 17, "female": 21}
    }
}

# Goal-based calorie adjustments
GOAL_CALORIE_ADJUST = {
    "slim":      -500,   # deficit for weight loss (~0.5kg/week)
    "moderate":   0,     # maintenance
    "bulk":      +400,   # surplus for muscle gain
    "tracking":   0      # tracking only — no transformation
}

# Macro ratios per goal
GOAL_MACRO_RATIOS = {
    "slim":      {"protein": 0.35, "carbs": 0.40, "fat": 0.25},
    "moderate":  {"protein": 0.25, "carbs": 0.50, "fat": 0.25},
    "bulk":      {"protein": 0.30, "carbs": 0.45, "fat": 0.25},
    "tracking":  {"protein": 0.25, "carbs": 0.50, "fat": 0.25}
}

# WHO RDA reference values for deficiency severity calculation
WHO_RDA_REFERENCE = {
    "hemoglobin":        {"male": 15.0,  "female": 13.0,  "unit": "g/dL"},
    "vitamin_d":         {"all": 50.0,   "unit": "ng/mL"},
    "vitamin_b12":       {"all": 500.0,  "unit": "pg/mL"},
    "blood_sugar_fasting": {"all": 85.0, "unit": "mg/dL"},
    "total_cholesterol": {"all": 180.0,  "unit": "mg/dL"},
    "iron_ferritin":     {"male": 100.0, "female": 60.0,  "unit": "ng/mL"},
    "tsh_thyroid":       {"all": 2.0,    "unit": "mIU/L"},
    "calcium":           {"all": 9.5,    "unit": "mg/dL"}
}
