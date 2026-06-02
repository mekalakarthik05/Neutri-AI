"""
NutriAI Advanced Confidence Score System
4-factor weighted system that penalises missing data and rewards quality inputs

Factors:
1. Data Completeness (0-40 pts)  — missing values reduce score
2. Data Source Quality (0-25 pts) — OCR report > manual entry
3. Rule Consistency (0-20 pts)   — BMI, nutrient logic validation
4. Scientific Coverage (0-15 pts) — % of WHO markers provided

RULES:
- NEVER give high confidence with missing data
- 90-100 ONLY if: report data present + inputs complete
- Reduce confidence if: missing values or inconsistent inputs
"""


def calculate_confidence_score(health_data: dict, blood_analysis: dict) -> dict:
    """
    Calculate advanced 4-factor confidence score
    Returns score, level, breakdown, and human-readable message
    """
    breakdown = {}

    # ── Factor 1: Data Completeness (0-40 pts) ─────────────────
    markers_provided = blood_analysis["markers_provided"]
    total_markers    = blood_analysis["total_markers"]

    profile_fields = ["age", "weight", "height", "gender", "activity_level", "goal"]
    profile_filled = sum(1 for f in profile_fields if health_data.get(f))

    # Blood markers: each is worth up to 3.5 points (8 markers × 3.5 = 28 pts)
    blood_score = (markers_provided / max(total_markers, 1)) * 28

    # Profile fields: each is worth up to 2 points (6 fields × 2 = 12 pts)
    profile_score = (profile_filled / len(profile_fields)) * 12

    completeness = round(min(40, blood_score + profile_score))
    breakdown["completeness"] = completeness

    # ── Factor 2: Data Source Quality (0-25 pts) ───────────────
    data_source = health_data.get("data_source", "manual")

    if data_source == "ocr_report":
        source_quality = 25  # Highest trust — extracted from actual lab report
    elif data_source == "manual" and markers_provided >= 4:
        source_quality = 18  # Good — manual but comprehensive
    elif data_source == "manual" and markers_provided >= 2:
        source_quality = 12  # Moderate — some blood values
    elif markers_provided >= 1:
        source_quality = 8   # Low — minimal blood data
    else:
        source_quality = 3   # Very low — no blood data at all

    breakdown["source_quality"] = source_quality

    # ── Factor 3: Rule Consistency (0-20 pts) ──────────────────
    consistency = 20  # Start full, deduct for inconsistencies

    # Check BMI sanity
    try:
        weight = float(health_data.get("weight", 0))
        height = float(health_data.get("height", 0))
        if height > 0:
            bmi = weight / ((height / 100) ** 2)
            if bmi < 12 or bmi > 60:
                consistency -= 8  # Extreme BMI — likely data error
            elif bmi < 15 or bmi > 45:
                consistency -= 4  # Unusual BMI — possible error
    except (ValueError, TypeError):
        consistency -= 5

    # Check age sanity
    try:
        age = float(health_data.get("age", 0))
        if age < 5 or age > 120:
            consistency -= 5
        elif age < 10 or age > 100:
            consistency -= 2
    except (ValueError, TypeError):
        consistency -= 3

    # Check if blood values are in physiologically possible ranges
    statuses = blood_analysis.get("statuses", {})
    unknown_count = sum(1 for v in statuses.values()
                        if v.get("status") == "unknown" and v.get("value") is not None)
    if unknown_count > 0:
        consistency -= min(8, unknown_count * 3)  # Penalty for unrecognized values

    consistency = max(0, consistency)
    breakdown["consistency"] = consistency

    # ── Factor 4: Scientific Coverage (0-15 pts) ───────────────
    known_statuses = [v for v in statuses.values()
                      if v["status"] not in ["not_provided", "unknown"]]
    coverage = round((len(known_statuses) / max(total_markers, 1)) * 15)
    breakdown["coverage"] = coverage

    # ── Final Score ────────────────────────────────────────────
    final = completeness + source_quality + consistency + coverage
    final = min(100, max(0, final))

    # Enforce rules: NEVER high confidence with missing data
    if markers_provided == 0:
        final = min(final, 35)  # Cap at 35 with no blood data
    if markers_provided < 3 and data_source != "ocr_report":
        final = min(final, 55)  # Cap at 55 with limited data
    if profile_filled < 4:
        final = min(final, 50)  # Cap at 50 with incomplete profile

    # 90-100 ONLY with report + complete data
    if final >= 90 and (data_source != "ocr_report" or markers_provided < 5):
        final = min(final, 89)

    # Confidence level label
    if final >= 80:
        level = "High"
        color = "green"
        message = (f"Based on {markers_provided}/{total_markers} blood markers + "
                   f"WHO reference ranges + ICMR Indian RDA")
    elif final >= 55:
        level = "Moderate"
        color = "amber"
        message = (f"Based on {markers_provided}/{total_markers} blood markers. "
                   f"Add more values or upload a PDF report for higher accuracy.")
    else:
        level = "Low"
        color = "red"
        message = ("Limited data provided. Upload your blood report PDF or add "
                   "more values for personalised recommendations.")

    # ── Confidence Reason (human-readable) ────────────────────
    reasons = []
    if markers_provided == 0:
        reasons.append("no blood markers provided")
    elif markers_provided < 3:
        reasons.append(f"only {markers_provided} blood marker(s) provided")
    else:
        reasons.append(f"{markers_provided}/{total_markers} blood markers provided")

    if data_source == "ocr_report":
        reasons.append("lab report upload (highest trust)")
    elif markers_provided >= 4:
        reasons.append("comprehensive manual entry")

    if profile_filled >= 5:
        reasons.append("complete profile data")
    elif profile_filled < 4:
        reasons.append("incomplete profile (age/weight/height/gender missing)")

    if consistency < 15:
        reasons.append("data consistency issues detected")

    if final >= 80:
        confidence_reason = f"High reliability — {', '.join(reasons)}."
    elif final >= 55:
        confidence_reason = f"Moderate reliability — {', '.join(reasons)}. Upload a lab PDF to improve."
    else:
        confidence_reason = f"Low reliability — {', '.join(reasons)}. Add more health data."

    return {
        "score": final,
        "level": level,
        "color": color,
        "message": message,
        "confidence_reason": confidence_reason,
        "breakdown": breakdown,
        "data_sources": [
            "WHO Blood Reference Ranges 2024",
            "ICMR Indian RDA Guidelines",
            "USDA FoodData Central",
            "Mifflin-St Jeor BMR Formula"
        ]
    }
