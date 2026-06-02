"""
NutriAI — Risk Prediction Engine
Predicts future health risks based on current deficiencies and severity.

Each risk includes:
  - condition:    Human-readable condition name
  - risk_level:   HIGH / MEDIUM / LOW
  - days_to_risk: Estimated days before clinical manifestation if untreated
  - caused_by:    Which deficiency drives it
  - prevention:   Actionable prevention step
"""


# ── Risk mapping: marker → risk rules ─────────────────────────
_RISK_MAP = {
    "hemoglobin": [
        {
            "condition":    "Iron Deficiency Anaemia",
            "risk_level":   "HIGH",
            "days_to_risk": 60,
            "prevention":   "Increase iron-rich foods (rajma, spinach, pumpkin seeds) + Vitamin C pairing",
            "triggers":     ["deficient", "low"],
        },
        {
            "condition":    "Chronic Fatigue Syndrome",
            "risk_level":   "MEDIUM",
            "days_to_risk": 90,
            "prevention":   "Manage iron levels; ensure 7–8 hours sleep; moderate exercise",
            "triggers":     ["borderline"],
        },
    ],
    "vitamin_d": [
        {
            "condition":    "Bone Density Loss (Osteopenia)",
            "risk_level":   "MEDIUM",
            "days_to_risk": 90,
            "prevention":   "15–20 min morning sunlight + eggs + fortified dairy daily",
            "triggers":     ["deficient", "insufficient", "low"],
        },
        {
            "condition":    "Immune Suppression",
            "risk_level":   "MEDIUM",
            "days_to_risk": 120,
            "prevention":   "Consistent Vitamin D supplementation + diet",
            "triggers":     ["deficient", "insufficient"],
        },
    ],
    "vitamin_b12": [
        {
            "condition":    "Peripheral Neuropathy (Nerve Damage)",
            "risk_level":   "HIGH",
            "days_to_risk": 45,
            "prevention":   "Daily curd/paneer + consider B12 supplementation (1000mcg/day)",
            "triggers":     ["deficient", "low"],
        },
        {
            "condition":    "Megaloblastic Anaemia",
            "risk_level":   "HIGH",
            "days_to_risk": 60,
            "prevention":   "Increase fermented dairy; if vegan, B12 supplementation is essential",
            "triggers":     ["deficient"],
        },
        {
            "condition":    "Brain Fog & Cognitive Decline",
            "risk_level":   "MEDIUM",
            "days_to_risk": 90,
            "prevention":   "B12-rich foods (eggs, dairy, meat) or sublingual B12 supplement",
            "triggers":     ["borderline", "low"],
        },
    ],
    "blood_sugar_fasting": [
        {
            "condition":    "Type 2 Diabetes",
            "risk_level":   "HIGH",
            "days_to_risk": 180,
            "prevention":   "Low-GI diet (oats, dal, millet), 30-min post-meal walk, reduce refined carbs",
            "triggers":     ["prediabetic", "high"],
        },
        {
            "condition":    "Insulin Resistance",
            "risk_level":   "MEDIUM",
            "days_to_risk": 120,
            "prevention":   "Intermittent fasting + methi seeds + bitter gourd",
            "triggers":     ["borderline", "prediabetic"],
        },
    ],
    "total_cholesterol": [
        {
            "condition":    "Cardiovascular Disease",
            "risk_level":   "HIGH",
            "days_to_risk": 365,
            "prevention":   "Oats (beta-glucan), garlic, flaxseeds; limit saturated fats; 30-min daily walk",
            "triggers":     ["high", "borderline_high"],
        },
        {
            "condition":    "Arterial Plaque Formation",
            "risk_level":   "MEDIUM",
            "days_to_risk": 240,
            "prevention":   "Mediterranean-inspired Indian diet; avoid trans fats and fried foods",
            "triggers":     ["borderline_high"],
        },
    ],
    "iron_ferritin": [
        {
            "condition":    "Severe Iron Deficiency Anaemia",
            "risk_level":   "HIGH",
            "days_to_risk": 45,
            "prevention":   "Iron-rich diet + Vitamin C pairing; avoid tea/coffee with meals",
            "triggers":     ["deficient", "low"],
        },
    ],
    "tsh_thyroid": [
        {
            "condition":    "Hypothyroidism",
            "risk_level":   "MEDIUM",
            "days_to_risk": 90,
            "prevention":   "Iodised salt, selenium-rich foods (Brazil nuts); consult endocrinologist",
            "triggers":     ["high", "hypothyroid"],
        },
        {
            "condition":    "Hyperthyroidism",
            "risk_level":   "MEDIUM",
            "days_to_risk": 90,
            "prevention":   "Avoid excess iodine; reduce cruciferous vegetables if raw; medical evaluation",
            "triggers":     ["low", "hyperthyroid"],
        },
    ],
}


def predict_health_risks(deficiencies: list) -> list:
    """
    Predict future health risks from current deficiencies.

    Args:
        deficiencies: List of {marker, status, value, priority} dicts from blood analysis

    Returns:
        List of risk dicts sorted by severity (HIGH first), then days_to_risk (soonest first)
    """
    risks = []
    seen  = set()   # deduplicate same condition from multiple triggers

    for deficiency in deficiencies:
        marker = deficiency.get("marker", "")
        status = deficiency.get("status", "").lower()

        if marker not in _RISK_MAP:
            continue

        for rule in _RISK_MAP[marker]:
            if status not in rule["triggers"]:
                continue
            key = rule["condition"]
            if key in seen:
                continue
            seen.add(key)

            risks.append({
                "condition":    rule["condition"],
                "risk_level":   rule["risk_level"],
                "days_to_risk": rule["days_to_risk"],
                "caused_by":    marker.replace("_", " ").title(),
                "current_status": status,
                "prevention":   rule["prevention"],
            })

    # Sort: HIGH first, then by days_to_risk ascending (most urgent first)
    level_order = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}
    risks.sort(key=lambda r: (level_order.get(r["risk_level"], 9), r["days_to_risk"]))

    return risks
