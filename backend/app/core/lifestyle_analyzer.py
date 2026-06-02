"""
NutriAI — Lifestyle Analyzer (Device Integration Simulation)
Analyses lifestyle factors and returns risk alerts.

In a production system, this would integrate with:
  - Wearable device APIs (steps, heart rate, sleep)
  - User self-reported habits
  - Smart scale weight data

Currently simulates device input via user-reported lifestyle fields.
"""

# ── Lifestyle risk rules ──────────────────────────────────────
_LIFESTYLE_RULES = [
    {
        "factor":       "smoking",
        "values":       [True, "yes", "1", 1, "daily", "occasional"],
        "risks": [
            {
                "condition":  "Lung Cancer Risk",
                "risk_level": "HIGH",
                "detail":     "Smoking is the #1 preventable cause of lung cancer. Risk increases with duration.",
                "action":     "Quit smoking — consult a cessation clinic or use nicotine replacement therapy.",
                "organ":      "Lungs",
            },
            {
                "condition":  "COPD (Chronic Obstructive Pulmonary Disease)",
                "risk_level": "HIGH",
                "detail":     "Smoking damages airway linings, leading to irreversible COPD over time.",
                "action":     "Lung function test (spirometry) recommended annually.",
                "organ":      "Lungs",
            },
            {
                "condition":  "Cardiovascular Disease",
                "risk_level": "HIGH",
                "detail":     "Nicotine narrows blood vessels, raises blood pressure, and increases clot risk.",
                "action":     "Quit smoking and monitor blood pressure monthly.",
                "organ":      "Heart",
            },
        ],
    },
    {
        "factor":       "drug_use",
        "values":       [True, "yes", "1", 1, "recreational", "regular"],
        "risks": [
            {
                "condition":  "Liver Damage (Hepatotoxicity)",
                "risk_level": "HIGH",
                "detail":     "Many substances are metabolised by the liver, causing oxidative damage over time.",
                "action":     "Liver function test (LFT) recommended. Consult a de-addiction specialist.",
                "organ":      "Liver",
            },
            {
                "condition":  "Kidney Impairment",
                "risk_level": "HIGH",
                "detail":     "Chronic substance use raises filtration pressure, leading to nephron damage.",
                "action":     "Creatinine and eGFR test recommended. Increase water intake.",
                "organ":      "Kidneys",
            },
            {
                "condition":  "Neurological Deterioration",
                "risk_level": "HIGH",
                "detail":     "Regular psychoactive use alters dopamine pathways and can cause irreversible neural damage.",
                "action":     "Neuropsychological evaluation recommended. De-addiction counselling strongly advised.",
                "organ":      "Brain",
            },
        ],
    },
    {
        "factor":       "alcohol",
        "values":       ["daily", "heavy", "regular"],
        "risks": [
            {
                "condition":  "Alcoholic Liver Disease",
                "risk_level": "HIGH",
                "detail":     "Daily alcohol consumption leads to fatty liver, hepatitis, and cirrhosis over years.",
                "action":     "Reduce to ≤1 unit/day or abstain. Liver function test recommended.",
                "organ":      "Liver",
            },
            {
                "condition":  "Pancreatitis Risk",
                "risk_level": "MEDIUM",
                "detail":     "Alcohol triggers pancreatic inflammation, especially with high-fat diet.",
                "action":     "Reduce alcohol consumption and follow low-fat diet.",
                "organ":      "Pancreas",
            },
        ],
    },
    {
        "factor":       "sleep_hours",
        "values":       ["less_than_6", "<6"],
        "risks": [
            {
                "condition":  "Metabolic Syndrome Risk",
                "risk_level": "MEDIUM",
                "detail":     "Sleep deprivation raises cortisol and ghrelin, driving weight gain and insulin resistance.",
                "action":     "Target 7–8 hours sleep. Avoid screens 1 hour before bed.",
                "organ":      "Metabolism",
            },
            {
                "condition":  "Immune System Suppression",
                "risk_level": "MEDIUM",
                "detail":     "Cytokine production during sleep is critical for immune defence.",
                "action":     "Consistent sleep schedule. Avoid caffeine after 3pm.",
                "organ":      "Immune System",
            },
        ],
    },
    {
        "factor":       "stress_level",
        "values_above": 7,    # numeric threshold
        "risks": [
            {
                "condition":  "Chronic Stress Disorder",
                "risk_level": "MEDIUM",
                "detail":     "Chronic high cortisol damages the hippocampus and raises cardiovascular risk.",
                "action":     "Mindfulness, yoga, or therapy. 20-min daily walk reduces cortisol by 15%.",
                "organ":      "Brain / Heart",
            },
        ],
    },
    {
        "factor":       "physical_activity",
        "values":       ["none", "sedentary", "never"],
        "risks": [
            {
                "condition":  "Sedentary Lifestyle Risk",
                "risk_level": "MEDIUM",
                "detail":     "Zero physical activity raises risk of obesity, T2 diabetes, and heart disease.",
                "action":     "Start with 20-min daily walk. Gradually build to 150 min/week of moderate exercise.",
                "organ":      "Cardiovascular / Metabolism",
            },
        ],
    },
]


def analyze_lifestyle(data: dict) -> dict:
    """
    Analyse lifestyle factors and return structured risk alerts.

    Args:
        data: dict with any of:
              smoking (bool/str), drug_use (bool/str), alcohol (str),
              sleep_hours (str), stress_level (int/str),
              physical_activity (str)

    Returns:
        {
            risks:          list of risk dicts,
            high_count:     int,
            medium_count:   int,
            total_risks:    int,
            summary:        str,
            positive_habits: list of str,   # things the user IS doing well
        }
    """
    risks       = []
    positive    = []

    for rule in _LIFESTYLE_RULES:
        factor = rule["factor"]
        value  = data.get(factor)

        if value is None:
            continue

        triggered = False

        # Numeric threshold check (e.g. stress_level > 7)
        if "values_above" in rule:
            try:
                if float(value) > rule["values_above"]:
                    triggered = True
            except (ValueError, TypeError):
                pass
        else:
            # String/boolean value check
            val_norm = str(value).lower().strip()
            if val_norm in [str(v).lower() for v in rule["values"]]:
                triggered = True

        if triggered:
            for risk in rule["risks"]:
                risks.append({
                    "condition":  risk["condition"],
                    "risk_level": risk["risk_level"],
                    "detail":     risk["detail"],
                    "action":     risk["action"],
                    "organ":      risk["organ"],
                    "caused_by":  factor.replace("_", " ").title(),
                })
        else:
            # User is doing well on this factor
            good_labels = {
                "smoking":           "Non-smoker ✓",
                "drug_use":          "No substance use ✓",
                "alcohol":           "Controlled alcohol ✓",
                "sleep_hours":       "Good sleep ✓",
                "stress_level":      "Stress managed ✓",
                "physical_activity": "Physically active ✓",
            }
            if factor in good_labels:
                positive.append(good_labels[factor])

    # Sort: HIGH first
    level_order = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}
    risks.sort(key=lambda r: level_order.get(r["risk_level"], 9))

    high_count   = sum(1 for r in risks if r["risk_level"] == "HIGH")
    medium_count = sum(1 for r in risks if r["risk_level"] == "MEDIUM")

    if not risks:
        summary = "No major lifestyle risk factors detected. Excellent habits!"
    elif high_count > 0:
        summary = (f"{high_count} HIGH-severity lifestyle risk(s) detected. "
                   f"Immediate lifestyle changes strongly recommended.")
    else:
        summary = (f"{medium_count} moderate lifestyle risk(s) detected. "
                   f"Targeted improvements will significantly reduce future risk.")

    return {
        "risks":          risks,
        "high_count":     high_count,
        "medium_count":   medium_count,
        "total_risks":    len(risks),
        "summary":        summary,
        "positive_habits": positive,
    }
