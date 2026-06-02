"""
NutriAI Core Analysis Engine
Processes user health data against WHO/ICMR reference data
Calculates confidence scores BEFORE sending to AI
This is what makes our recommendations trustworthy - not blind AI

Enhanced: severity levels, tracking-only goal, deterministic scoring,
          risk prediction, health score, personalisation, lifestyle analysis,
          evidence explainer, data validation, 30-day action plan
"""
from .who_ranges       import WHO_BLOOD_RANGES, ICMR_RDA, GOAL_CALORIE_ADJUST, GOAL_MACRO_RATIOS, WHO_RDA_REFERENCE
from .deficiency_map   import DEFICIENCY_FOOD_MAP, DAILY_ACTIONS
from .confidence       import calculate_confidence_score
from .risk_predictor   import predict_health_risks
from .health_score     import calculate_health_score
from .personalizer     import generate_personalized_plan
from .lifestyle_analyzer import analyze_lifestyle
from .explainer        import generate_explanations
from .data_validator   import validate_health_data
from .action_plan      import generate_action_plan


def analyse_blood_values(health_data: dict) -> dict:
    """
    Step 1: Analyse blood values against WHO ranges
    Returns deficiencies, statuses, severity levels, and priority flags
    """
    gender = health_data.get("gender", "male").lower()
    deficiencies = []
    statuses = {}
    priority_conditions = []
    severity_levels = {}

    blood_map = {
        "hemoglobin":        health_data.get("hemoglobin"),
        "vitamin_d":         health_data.get("vitamin_d"),
        "vitamin_b12":       health_data.get("vitamin_b12"),
        "blood_sugar_fasting": health_data.get("blood_sugar"),
        "total_cholesterol": health_data.get("cholesterol"),
        "iron_ferritin":     health_data.get("iron_ferritin"),
        "tsh_thyroid":       health_data.get("tsh"),
        "calcium":           health_data.get("calcium"),
    }

    for marker, value in blood_map.items():
        if value is None:
            statuses[marker] = {"status": "not_provided", "value": None}
            continue

        value = float(value)
        ref = WHO_BLOOD_RANGES.get(marker, {})
        ranges = ref.get("ranges", {})

        # Use gender-specific or universal ranges
        range_set = ranges.get(gender, ranges.get("all", {}))

        status = "unknown"
        for level, (low, high) in range_set.items():
            if low <= value < high:
                status = level
                break

        statuses[marker] = {
            "status": status,
            "value": value,
            "unit": ref.get("unit", ""),
            "risk": ref.get("deficiency_risk", ""),
            "food_fix": ref.get("food_fix", [])
        }

        # Calculate severity for every marker with a value
        severity_info = _calculate_severity(marker, value, gender)
        severity_levels[marker] = severity_info

        # Flag deficiencies
        if status in ["deficient", "low", "insufficient", "high", "prediabetic", "diabetic", "borderline"]:
            deficiencies.append({
                "marker": marker,
                "status": status,
                "value": value,
                "priority": "CRITICAL" if status in ["diabetic", "deficient"] else "HIGH",
                "severity": severity_info
            })
            if status in ["CRITICAL", "diabetic", "deficient"]:
                priority_conditions.append(marker)

    return {
        "statuses": statuses,
        "deficiencies": deficiencies,
        "severity_levels": severity_levels,
        "priority_conditions": priority_conditions,
        "markers_provided": sum(1 for v in blood_map.values() if v is not None),
        "total_markers": len(blood_map)
    }


def _calculate_severity(marker: str, value: float, gender: str) -> dict:
    """
    Calculate deficiency severity as % gap from optimal reference value
    Returns: severity label (Low/Medium/High), gap%, and reference value
    """
    ref_data = WHO_RDA_REFERENCE.get(marker, {})
    if not ref_data:
        return {"label": "Unknown", "gap_percent": 0, "reference": None}

    # Get gender-specific or universal reference
    reference = ref_data.get(gender, ref_data.get("all", 0))
    if reference == 0:
        return {"label": "Unknown", "gap_percent": 0, "reference": 0}

    # For markers where HIGH is bad (blood_sugar, cholesterol, tsh)
    high_is_bad = marker in ["blood_sugar_fasting", "total_cholesterol", "tsh_thyroid"]

    if high_is_bad:
        if value <= reference:
            gap_percent = 0
        else:
            gap_percent = round(((value - reference) / reference) * 100, 1)
    else:
        if value >= reference:
            gap_percent = 0
        else:
            gap_percent = round(((reference - value) / reference) * 100, 1)

    # Map gap to severity
    if gap_percent == 0:
        label = "Normal"
    elif gap_percent <= 15:
        label = "Low"
    elif gap_percent <= 35:
        label = "Medium"
    else:
        label = "High"

    return {
        "label": label,
        "gap_percent": gap_percent,
        "reference": reference,
        "actual": value,
        "unit": ref_data.get("unit", "")
    }


def calculate_tdee(health_data: dict) -> dict:
    """
    Step 2: Calculate Total Daily Energy Expenditure using Mifflin-St Jeor formula
    This is the scientifically validated calorie calculation
    """
    age    = float(health_data.get("age", 25))
    weight = float(health_data.get("weight", 70))  # kg
    height = float(health_data.get("height", 170)) # cm
    gender = health_data.get("gender", "male").lower()
    activity = health_data.get("activity_level", "moderate").lower()
    goal   = health_data.get("goal", "moderate").lower()

    # BMI calculation + WHO classification
    height_m = height / 100
    bmi = round(weight / (height_m ** 2), 1) if height_m > 0 else 0

    if bmi < 18.5:
        bmi_category = "Underweight"
    elif bmi < 25.0:
        bmi_category = "Normal"
    elif bmi < 30.0:
        bmi_category = "Overweight"
    else:
        bmi_category = "Obese"

    # Mifflin-St Jeor BMR
    if gender == "male":
        bmr = (10 * weight) + (6.25 * height) - (5 * age) + 5
    else:
        bmr = (10 * weight) + (6.25 * height) - (5 * age) - 161

    # Activity multiplier
    activity_multipliers = {
        "sedentary":  1.2,
        "light":      1.375,
        "moderate":   1.55,
        "active":     1.725,
        "very_active": 1.9
    }
    multiplier = activity_multipliers.get(activity, 1.55)
    tdee = round(bmr * multiplier)

    # Goal adjustment — support "tracking" as a goal
    goal_map = {
        "slim": "slim", "lose": "slim",
        "bulk": "bulk", "gain": "bulk",
        "moderate": "moderate", "maintain": "moderate",
        "tracking": "tracking"
    }
    goal_key = goal_map.get(goal, "moderate")
    target_calories = tdee + GOAL_CALORIE_ADJUST.get(goal_key, 0)

    # User's custom calorie override
    custom_calories = health_data.get("target_calories")
    if custom_calories:
        target_calories = int(custom_calories)

    # Macro breakdown
    macros = GOAL_MACRO_RATIOS.get(goal_key, GOAL_MACRO_RATIOS["moderate"])
    protein_g  = round((target_calories * macros["protein"]) / 4)
    carbs_g    = round((target_calories * macros["carbs"])   / 4)
    fat_g      = round((target_calories * macros["fat"])     / 9)

    return {
        "bmr": round(bmr),
        "tdee": tdee,
        "bmi": bmi,
        "bmi_category": bmi_category,
        "target_calories": target_calories,
        "goal": goal_key,
        "macros": {
            "protein_g": protein_g,
            "carbs_g": carbs_g,
            "fat_g": fat_g
        },
        "meal_split": {
            "breakfast": round(target_calories * 0.25),
            "lunch":     round(target_calories * 0.35),
            "dinner":    round(target_calories * 0.30),
            "snacks":    round(target_calories * 0.10)
        }
    }


def get_deficiency_foods(blood_analysis: dict, diet_type: str = "vegetarian") -> dict:
    """
    Step 4: Map deficiencies to specific foods from our real data
    """
    recommended_foods = {}
    for deficiency in blood_analysis["deficiencies"]:
        marker  = deficiency["marker"]
        status  = deficiency["status"]
        map_key = f"{marker.replace('_ferritin','').replace('blood_','')}_{status}".replace("__","_")

        # Try exact key, fallback to generic
        food_data = DEFICIENCY_FOOD_MAP.get(map_key) or DEFICIENCY_FOOD_MAP.get(f"{marker}_low")
        if food_data:
            # Filter by diet if needed
            foods = food_data["foods"]
            if diet_type in ["vegetarian", "vegan"]:
                foods = {k: v for k, v in foods.items()
                         if k not in ["salmon", "liver", "chicken"]}

            recommended_foods[marker] = {
                "priority":    food_data["priority"],
                "foods":       foods,
                "avoid":       food_data["avoid"],
                "daily_action": food_data["daily_action"],
                "deficiency":  deficiency
            }

    return recommended_foods


def get_daily_actions(goal: str, deficiencies: list) -> list:
    """
    Step 5: Build personalised daily action plan
    """
    goal_map = {"slim": "weight_loss", "bulk": "muscle_gain", "moderate": "maintenance", "tracking": "tracking"}
    goal_key = goal_map.get(goal, "maintenance")
    actions  = list(DAILY_ACTIONS.get(goal_key, []))

    # Add deficiency-specific actions
    for d in deficiencies:
        marker   = d["marker"]
        food_data = DEFICIENCY_FOOD_MAP.get(f"{marker}_low")
        if food_data and food_data.get("daily_action"):
            actions.append({
                "action":   food_data["daily_action"],
                "duration": "Daily",
                "benefit":  f"Addresses your {marker.replace('_', ' ')} deficiency"
            })

    return actions[:8]  # Max 8 actions to keep it focused


def build_trust_analysis(health_data: dict, confidence: dict) -> dict:
    """
    Step 6: Trust + Explainability layer
    Returns transparency information about how recommendations are generated
    """
    data_source = "manual_entry"
    if health_data.get("data_source") == "ocr_report":
        data_source = "ocr_report"

    return {
        "data_source": data_source,
        "scientific_basis": ["WHO Blood Reference Ranges 2024", "ICMR Indian RDA Guidelines"],
        "calculation_type": "deterministic",
        "ai_dependency": "low" if confidence["score"] >= 60 else "medium",
        "explanation": (
            f"Analysis is {confidence['score']}% based on real medical data. "
            f"Calorie targets use Mifflin-St Jeor formula (peer-reviewed). "
            f"Blood markers are compared against WHO reference ranges. "
            f"AI is used ONLY to format meal plans from pre-analysed data — not to make medical decisions."
        ),
        "improvement_suggestion": _get_improvement_suggestion(confidence)
    }


def _get_improvement_suggestion(confidence: dict) -> str:
    """Generate specific improvement suggestions based on confidence breakdown"""
    breakdown = confidence.get("breakdown", {})
    suggestions = []

    if breakdown.get("completeness", 0) < 60:
        suggestions.append("Upload a blood report PDF to increase data completeness")
    if breakdown.get("source_quality", 0) < 50:
        suggestions.append("Use PDF report upload instead of manual entry for higher source quality")
    if breakdown.get("consistency", 0) < 70:
        suggestions.append("Review entered values for potential inconsistencies")
    if breakdown.get("coverage", 0) < 50:
        suggestions.append("Add more blood markers (Vitamin D, B12, Iron) for better coverage")

    return ". ".join(suggestions) if suggestions else "Your data quality is good. Maintain regular blood testing."


def run_full_analysis(health_data: dict) -> dict:
    """
    Master function — runs all steps and returns complete analysis.
    Now includes: validation, risk prediction, health score, personalised plan,
                  lifestyle analysis, evidence explanations, 30-day action plan.
    """
    # 0. Validate & clean input
    validation   = validate_health_data(health_data)
    health_data  = validation["data"]
    data_issues  = validation["issues"] + [
        {"field": "warn", "issue": w, "severity": "INFO"}
        for w in validation["warnings"]
    ]

    # 1. Core analysis
    blood_analysis   = analyse_blood_values(health_data)
    calorie_data     = calculate_tdee(health_data)
    confidence       = calculate_confidence_score(health_data, blood_analysis)
    deficiency_foods = get_deficiency_foods(blood_analysis, health_data.get("diet_type", "vegetarian"))
    daily_actions    = get_daily_actions(calorie_data["goal"], blood_analysis["deficiencies"])
    trust_analysis   = build_trust_analysis(health_data, confidence)

    # 2. Preventive intelligence modules
    deficiencies      = blood_analysis["deficiencies"]
    health_score      = calculate_health_score(deficiencies)
    future_risks      = predict_health_risks(deficiencies)
    personalized_plan = generate_personalized_plan(health_data, deficiencies)
    lifestyle_risks   = analyze_lifestyle(health_data)
    explanations      = generate_explanations(deficiencies, health_data)
    next_steps        = generate_action_plan(deficiencies, calorie_data["goal"], health_data)

    return {
        # Existing fields
        "blood_analysis":    blood_analysis,
        "calorie_data":      calorie_data,
        "confidence":        confidence,
        "deficiency_foods":  deficiency_foods,
        "daily_actions":     daily_actions,
        "trust_analysis":    trust_analysis,
        "severity_levels":   blood_analysis["severity_levels"],
        "user_profile":      health_data,
        # Preventive intelligence fields
        "health_score":      health_score,
        "future_risks":      future_risks,
        "personalized_plan": personalized_plan,
        "lifestyle_risks":   lifestyle_risks,
        # New fields
        "explanations":      explanations,
        "confidence_score":  confidence["score"],
        "confidence_reason": confidence.get("confidence_reason", ""),
        "data_issues":       data_issues,
        "next_steps":        next_steps,
        "deficiencies":      deficiencies,
    }
