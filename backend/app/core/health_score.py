"""
NutriAI — Health Score Engine
Calculates a 0-100 health score from deficiency severity.

Scoring philosophy:
  - Start at 100 (perfect health)
  - Deduct points for each deficiency based on severity and priority
  - Bonus points for good markers (all normal values)
  - Score reflects current metabolic health — NOT fitness

Score interpretation:
  90-100: Excellent   — optimal blood markers
  75-89:  Good        — minor issues, manageable
  60-74:  Fair        — moderate concerns, action needed
  40-59:  Poor        — significant deficiencies, prioritise correction
   0-39:  Critical    — multiple high-severity deficiencies
"""


# Deduction table per severity/priority combination
_DEDUCTIONS = {
    # (priority, status) → points to deduct
    ("HIGH", "deficient"):       25,
    ("HIGH", "low"):             20,
    ("HIGH", "high"):            20,
    ("HIGH", "prediabetic"):     18,
    ("HIGH", "borderline"):      12,
    ("MEDIUM", "deficient"):     18,
    ("MEDIUM", "insufficient"):  14,
    ("MEDIUM", "low"):           12,
    ("MEDIUM", "high"):          12,
    ("MEDIUM", "borderline"):     8,
    ("MEDIUM", "borderline_high"): 8,
    ("MEDIUM", "hypothyroid"):   10,
    ("MEDIUM", "hyperthyroid"):  10,
    ("LOW", "deficient"):        10,
    ("LOW", "low"):               7,
    ("LOW", "borderline"):        5,
}

# Bonus for normal markers (reward completeness + good data)
_NORMAL_BONUS = 2      # per normal marker
_MAX_BONUS    = 10     # cap the bonus


def calculate_health_score(deficiencies: list) -> dict:
    """
    Calculate a holistic health score from blood analysis deficiencies.

    Args:
        deficiencies: List of {marker, status, priority, value} dicts

    Returns:
        {
            score:       int (0-100),
            level:       str  (Excellent / Good / Fair / Poor / Critical),
            color:       str  (hex color for UI),
            summary:     str  (human readable),
            deductions:  list of {marker, points, reason},
            bonus_points: int
        }
    """
    score       = 100
    deductions  = []
    normal_count = 0

    for d in deficiencies:
        priority = d.get("priority", "LOW").upper()
        status   = d.get("status", "").lower()
        marker   = d.get("marker", "unknown")

        key = (priority, status)
        pts = _DEDUCTIONS.get(key, 0)

        if status in ("normal", "optimal", "not_provided"):
            if status == "normal":
                normal_count += 1
            continue

        if pts > 0:
            score -= pts
            deductions.append({
                "marker": marker.replace("_", " ").title(),
                "status": status,
                "priority": priority,
                "points_deducted": pts,
            })

    # Apply bonus for good markers
    bonus = min(_MAX_BONUS, normal_count * _NORMAL_BONUS)
    score = min(100, score + bonus)
    score = max(0, score)   # floor at 0

    # Interpret
    if score >= 90:
        level   = "Excellent"
        color   = "#00e5a0"
        summary = "Your blood markers are in excellent shape. Keep up your current lifestyle."
    elif score >= 75:
        level   = "Good"
        color   = "#7c6ff7"
        summary = "Good overall health. Minor issues detected — addressable through diet changes."
    elif score >= 60:
        level   = "Fair"
        color   = "#f5a623"
        summary = "Moderate health concerns detected. Follow the personalized plan consistently."
    elif score >= 40:
        level   = "Poor"
        color   = "#ff8c42"
        summary = "Significant deficiencies present. Medical consultation recommended alongside diet changes."
    else:
        level   = "Critical"
        color   = "#ff4d6d"
        summary = "Critical deficiencies detected. Please consult a doctor urgently."

    return {
        "score":        score,
        "level":        level,
        "color":        color,
        "summary":      summary,
        "deductions":   deductions,
        "bonus_points": bonus,
        "normal_markers": normal_count,
    }
