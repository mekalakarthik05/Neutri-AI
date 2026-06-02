"""
NutriAI — Data Validator
Validates and sanitises incoming health data before analysis.

Returns:
  - cleaned data (coerced to correct types)
  - list of data_issues (missing required, out-of-range, inconsistencies)
  - is_valid flag

Design: Never block the analysis — only flag issues so confidence score can reflect them.
"""


# ── Field definitions ─────────────────────────────────────────
_REQUIRED = ["age", "gender", "weight", "height"]

_NUMERIC_RANGES = {
    "age":            (10,  120,  "years"),
    "weight":         (20,  300,  "kg"),
    "height":         (100, 250,  "cm"),
    "hemoglobin":     (3,   25,   "g/dL"),
    "vitamin_d":      (1,   200,  "ng/mL"),
    "vitamin_b12":    (50,  2000, "pg/mL"),
    "blood_sugar":    (40,  600,  "mg/dL"),
    "cholesterol":    (50,  500,  "mg/dL"),
    "iron_ferritin":  (1,   500,  "ng/mL"),
    "tsh":            (0.01, 50,  "mIU/L"),
    "calcium":        (5,   15,   "mg/dL"),
    "target_calories":(500, 6000, "kcal"),
    "budget_inr":     (20,  5000, "INR"),
}

_VALID_GENDERS    = {"male", "female", "other"}
_VALID_GOALS      = {"slim", "moderate", "bulk", "tracking"}
_VALID_ACTIVITIES = {"sedentary", "light", "moderate", "active", "very_active"}
_VALID_DIETS      = {"vegetarian", "vegan", "eggetarian", "non_vegetarian", "non-vegetarian"}


def validate_health_data(raw: dict) -> dict:
    """
    Validate and clean incoming health data.

    Returns:
        {
            data:       dict,   # cleaned/coerced values
            issues:     list,   # [{field, issue, severity}]
            is_valid:   bool,   # True if required fields present
            warnings:   list,   # non-blocking warnings
        }
    """
    data     = dict(raw)   # copy
    issues   = []
    warnings = []

    # ── 1. Required fields ────────────────────────────────────
    for field in _REQUIRED:
        val = data.get(field)
        if val is None or str(val).strip() == "":
            issues.append({
                "field":    field,
                "issue":    f"{field} is required but missing.",
                "severity": "ERROR",
            })

    # ── 2. Numeric coercion + range checks ───────────────────
    for field, (lo, hi, unit) in _NUMERIC_RANGES.items():
        raw_val = data.get(field)
        if raw_val is None or str(raw_val).strip() in ("", "null", "None"):
            data[field] = None
            continue
        try:
            val = float(raw_val)
            data[field] = val
            if not (lo <= val <= hi):
                issues.append({
                    "field":    field,
                    "issue":    f"{field} value {val} {unit} is outside expected range ({lo}–{hi}).",
                    "severity": "WARNING",
                })
        except (ValueError, TypeError):
            issues.append({
                "field":    field,
                "issue":    f"{field} has invalid value '{raw_val}' — expected a number.",
                "severity": "WARNING",
            })
            data[field] = None

    # ── 3. Gender normalisation ───────────────────────────────
    gender = str(data.get("gender", "")).strip().lower()
    if gender and gender not in _VALID_GENDERS:
        warnings.append(f"Gender '{gender}' not recognised — defaulting to 'male'.")
        data["gender"] = "male"
    else:
        data["gender"] = gender or "male"

    # ── 4. Goal normalisation ─────────────────────────────────
    goal = str(data.get("goal", "moderate")).strip().lower()
    if goal not in _VALID_GOALS:
        warnings.append(f"Goal '{goal}' not recognised — defaulting to 'moderate'.")
        data["goal"] = "moderate"
    else:
        data["goal"] = goal

    # ── 5. Activity level ─────────────────────────────────────
    act = str(data.get("activity_level", "sedentary")).strip().lower()
    if act not in _VALID_ACTIVITIES:
        warnings.append(f"Activity level '{act}' mapped to 'sedentary'.")
        data["activity_level"] = "sedentary"

    # ── 6. Diet type ──────────────────────────────────────────
    diet = str(data.get("diet_type", "vegetarian")).strip().lower().replace("-", "_")
    if diet not in _VALID_DIETS:
        warnings.append(f"Diet type '{diet}' not recognised — defaulting to 'vegetarian'.")
        data["diet_type"] = "vegetarian"
    else:
        data["diet_type"] = diet

    # ── 7. Logical consistency checks ────────────────────────
    age    = data.get("age")
    weight = data.get("weight")
    height = data.get("height")

    if age and weight and height:
        try:
            bmi = float(weight) / ((float(height) / 100) ** 2)
            if bmi < 12 or bmi > 60:
                warnings.append(
                    f"Calculated BMI ({bmi:.1f}) seems implausible "
                    f"for weight={weight}kg height={height}cm — double-check inputs."
                )
        except Exception:
            pass

    # ── 8. Budget default ─────────────────────────────────────
    if not data.get("budget_inr"):
        data["budget_inr"] = 120

    is_valid = not any(i["severity"] == "ERROR" for i in issues)

    return {
        "data":     data,
        "issues":   issues,
        "warnings": warnings,
        "is_valid": is_valid,
    }
