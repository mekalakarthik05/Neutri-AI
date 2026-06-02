"""
NutriAI — Explainer Engine
Generates evidence-based, human-readable explanations for each deficiency
and the overall analysis. Answers "WHY does this matter to ME?"

Design: Every explanation is grounded in the user's actual values — not generic.
"""


# Scientific references for each marker
_EVIDENCE = {
    "hemoglobin": {
        "mechanism":  "Hemoglobin carries oxygen to every cell in your body. Low levels mean your muscles and brain get less oxygen.",
        "consequence":"Uncorrected anaemia causes chronic fatigue, reduced cognition, and in severe cases, heart strain.",
        "source":     "WHO Global Anaemia Targets 2025 | ICMR Indian Nutritional Guidelines",
    },
    "vitamin_d": {
        "mechanism":  "Vitamin D regulates calcium absorption, immune function, and over 200 genes.",
        "consequence":"Deficiency leads to bone softening, muscle weakness, and suppressed immunity within months.",
        "source":     "ICMR 2023 Vit D Task Force | Endocrine Society Clinical Practice Guidelines",
    },
    "vitamin_b12": {
        "mechanism":  "B12 is essential for nerve myelin sheath formation and DNA synthesis.",
        "consequence":"Deficiency causes irreversible nerve damage (neuropathy) and megaloblastic anaemia if unaddressed for months.",
        "source":     "BMJ 2014 B12 Deficiency Review | AIIMS Delhi Nutrition Guidelines",
    },
    "blood_sugar_fasting": {
        "mechanism":  "Elevated fasting glucose signals insulin resistance — your cells are not absorbing glucose efficiently.",
        "consequence":"Prediabetes progresses to Type 2 Diabetes in 3–5 years without lifestyle intervention for ~30% of cases.",
        "source":     "IDF Diabetes Atlas 2023 | ICMR Diabetes Guidelines",
    },
    "total_cholesterol": {
        "mechanism":  "High LDL cholesterol deposits in artery walls, narrowing blood flow over years.",
        "consequence":"Increased risk of heart attack and stroke — the #1 cause of death in urban India.",
        "source":     "ACC/AHA Cholesterol Guidelines 2023 | Cardiological Society of India",
    },
    "iron_ferritin": {
        "mechanism":  "Ferritin is your body's iron storage reserve. Low ferritin means you're depleting reserves before symptoms appear.",
        "consequence":"Progresses to full iron-deficiency anaemia, causing extreme fatigue, hair loss, and impaired immunity.",
        "source":     "British Journal of Haematology 2021 | ICMR Micronutrient Guidelines",
    },
    "tsh_thyroid": {
        "mechanism":  "TSH controls your metabolic rate. Abnormal TSH means your thyroid is over- or under-active.",
        "consequence":"Affects weight, energy, mood, heart rate, and fertility if untreated for months.",
        "source":     "American Thyroid Association 2023 | AIIMS Endocrinology Guidelines",
    },
    "calcium": {
        "mechanism":  "Calcium maintains bone density, nerve signalling, and muscle contractions.",
        "consequence":"Low calcium combined with Vitamin D deficiency accelerates osteoporosis — bone fracture risk rises significantly.",
        "source":     "NOF Clinician's Guide 2023 | ICMR Calcium RDA Guidelines",
    },
}

_SEVERITY_URGENCY = {
    "HIGH":   "This requires your immediate attention.",
    "MEDIUM": "This needs correction within the next 4-8 weeks.",
    "LOW":    "Worth monitoring and addressing over the next few months.",
}


def generate_explanations(deficiencies: list, user_profile: dict) -> dict:
    """
    Generate evidence-based, personalised explanations.

    Args:
        deficiencies:  list of {marker, status, value, priority} dicts
        user_profile:  dict with age, gender, goal, diet_type

    Returns:
        {
            per_deficiency:  [{marker, explanation, evidence, urgency}],
            overall_summary: str,
            ai_insight:      str,   # human-like card text
            emotional_line:  str,   # urgency message
        }
    """
    age     = user_profile.get("age", "?")
    gender  = user_profile.get("gender", "person")
    goal    = user_profile.get("goal", "moderate")
    diet    = user_profile.get("diet_type", "vegetarian")

    per_deficiency = []
    high_count     = sum(1 for d in deficiencies if d.get("priority") == "HIGH")

    for d in deficiencies:
        marker   = d.get("marker", "")
        status   = d.get("status", "low")
        value    = d.get("value")
        priority = d.get("priority", "MEDIUM")
        ev       = _EVIDENCE.get(marker, {})

        marker_label = marker.replace("_", " ").title()
        val_str      = f" (your value: {value})" if value is not None else ""

        urgency = _SEVERITY_URGENCY.get(priority, "")
        mech    = ev.get("mechanism", f"{marker_label} plays a key role in your metabolism.")
        conseq  = ev.get("consequence", "Leaving this unaddressed can affect your quality of life.")
        source  = ev.get("source", "WHO / ICMR Guidelines")

        # Personalise based on diet
        diet_tip = ""
        if diet in ("vegetarian", "vegan") and marker in ("hemoglobin", "iron_ferritin"):
            diet_tip = " As a vegetarian, pair plant iron with Vitamin C sources (lemon, amla) to triple absorption."
        elif diet in ("vegetarian", "vegan") and marker == "vitamin_b12":
            diet_tip = " Vegetarians are at higher risk — fermented foods (idli, curd, kimchi) are your best dietary source."

        explanation = (
            f"{marker_label} is currently {status}{val_str}. "
            f"{mech} "
            f"{conseq}{diet_tip} "
            f"{urgency}"
        )

        per_deficiency.append({
            "marker":      marker,
            "label":       marker_label,
            "status":      status,
            "priority":    priority,
            "explanation": explanation,
            "evidence":    source,
            "urgency":     urgency,
        })

    # Overall summary
    if not deficiencies:
        overall = (f"Your {age}-year-old {gender} profile shows no major deficiencies detected in the values provided. "
                   f"Your {goal} goal is well-supported by your current nutrition status.")
        ai_insight = "Your markers look healthy. Focus on consistency and prevention."
        emotional  = "Maintain your habits — prevention is always better than treatment."
    elif high_count == 0:
        overall = (f"You have {len(deficiencies)} moderate nutritional concern(s). "
                   f"With targeted diet changes, these are fully addressable within 6-8 weeks.")
        ai_insight = (f"Based on your profile ({age}yr {gender}, {goal} goal), "
                      f"the detected deficiencies are common in Indian urban adults and highly correctable through diet and sunlight.")
        emotional  = "These moderate concerns — left unaddressed for months — can quietly escalate into chronic conditions."
    else:
        overall = (f"You have {high_count} HIGH-priority and {len(deficiencies) - high_count} moderate deficiency concern(s). "
                   f"This pattern is commonly seen in {gender}s with {diet} diet in urban India. "
                   f"Targeted correction through diet changes can show improvement within 4-6 weeks.")
        ai_insight = (f"Your data tells a clear story: a {age}-year-old {gender} on a {diet} diet "
                      f"with {high_count} HIGH-severity deficiency/ies. "
                      f"This is not just a number — it means your body is currently running below capacity. "
                      f"The good news: this is fixable with consistent dietary changes.")
        emotional  = (f"If not addressed, {'these deficiencies' if high_count > 1 else 'this deficiency'} "
                      f"can affect your energy, immunity, and long-term health within weeks to months.")

    return {
        "per_deficiency": per_deficiency,
        "overall_summary": overall,
        "ai_insight":     ai_insight,
        "emotional_line": emotional,
        "sources":        list({ev.get("source") for ev in
                                [_EVIDENCE.get(d.get("marker", ""), {}) for d in deficiencies]
                                if ev.get("source")}),
    }
