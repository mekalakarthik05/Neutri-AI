"""
NutriAI — Quick audit test (no server needed — tests logic directly).
Run: python audit_test.py
"""
import sys, os, json

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

PASS = "[PASS]"
FAIL = "[FAIL]"
results = []

def check(label, expr, note=""):
    status = PASS if expr else FAIL
    msg = f"  {status}  {label}"
    if note: msg += f"  => {note}"
    results.append((expr, msg))
    print(msg)

print()
print("=" * 60)
print("  NutriAI — Audit Test (Direct Logic)")
print("=" * 60)

# ── Import all core modules ────────────────────────────────────
print("\n[1] Module Imports")
try:
    from backend.app.core.analyser import run_full_analysis
    check("analyser.py imports OK", True)
except Exception as e:
    check("analyser.py imports OK", False, str(e))

try:
    from backend.app.core.confidence import calculate_confidence_score
    check("confidence.py imports OK", True)
except Exception as e:
    check("confidence.py imports OK", False, str(e))

try:
    from backend.app.core.meal_generator import build_grounded_prompt, get_demo_meal_plan
    check("meal_generator.py imports OK", True)
except Exception as e:
    check("meal_generator.py imports OK", False, str(e))

try:
    from backend.app.services.ocr_engine import extract_from_pdf
    check("ocr_engine.py imports OK", True)
except Exception as e:
    check("ocr_engine.py imports OK", False, str(e))

try:
    from backend.app.services.chatbot import get_chat_reply
    check("chatbot.py imports OK", True, "(uses lazy AI import)")
except Exception as e:
    check("chatbot.py imports OK", False, str(e))

try:
    from backend.app.api.routes import bp, init_db
    check("routes.py imports OK", True)
except Exception as e:
    check("routes.py imports OK", False, str(e))

try:
    from backend.app import create_app
    check("app factory imports OK", True)
except Exception as e:
    check("app factory imports OK", False, str(e))

# ── User A: female vegetarian, slim, deficient ─────────────────
print("\n[2] Analysis: female / slim / deficient (Hb=10.5, VitD=15)")
try:
    a1 = run_full_analysis({
        "user_id":1, "name":"Priya", "age":28, "gender":"female",
        "weight":58, "height":162, "activity_level":"sedentary",
        "diet_type":"vegetarian", "goal":"slim",
        "hemoglobin":10.5, "vitamin_d":15, "blood_sugar":98
    })
    cal_a  = a1["calorie_data"]
    conf_a = a1["confidence"]
    defs_a = a1["blood_analysis"]["deficiencies"]
    cals_a = cal_a["target_calories"]
    prot_a = cal_a["macros"]["protein_g"]
    print(f"     Calories={cals_a} | Protein={prot_a}g | TDEE={cal_a['tdee']}")
    print(f"     BMI={cal_a['bmi']} ({cal_a['bmi_category']})")
    print(f"     Confidence={conf_a['score']}/100 ({conf_a['level']})")
    print(f"     Breakdown={conf_a['breakdown']}")
    print(f"     Deficiencies={[d['marker'] for d in defs_a]}")
    check("Returns calorie_data",  "calorie_data" in a1)
    check("Returns confidence",    "confidence"   in a1)
    check("Returns blood_analysis","blood_analysis" in a1)
    check("Slim = deficit",        cals_a < cal_a["tdee"], f"{cals_a}<{cal_a['tdee']}")
    check("Deficiencies detected", len(defs_a) >= 1, f"{len(defs_a)} markers flagged")
    check("BMI category set",      cal_a["bmi_category"] in ["Underweight","Normal","Overweight","Obese"])
    check("Breakdown has 4 keys",  set(conf_a["breakdown"].keys()) >= {"completeness","source_quality","consistency","coverage"})
    check("Score < 80 (missing data)", conf_a["score"] < 80, f"{conf_a['score']}/100")
except Exception as e:
    check("User-A analysis runs", False, str(e))
    cals_a, prot_a = 0, 0

# ── User B: male bulk healthy ──────────────────────────────────
print("\n[3] Analysis: male / bulk / healthy blood values")
try:
    a2 = run_full_analysis({
        "user_id":2, "name":"Rahul", "age":22, "gender":"male",
        "weight":70, "height":178, "activity_level":"active",
        "diet_type":"non_vegetarian", "goal":"bulk",
        "hemoglobin":15.2, "vitamin_d":55, "vitamin_b12":320
    })
    cal_b  = a2["calorie_data"]
    cals_b = cal_b["target_calories"]
    prot_b = cal_b["macros"]["protein_g"]
    print(f"     Calories={cals_b} | Protein={prot_b}g | TDEE={cal_b['tdee']}")
    check("User-B analysis runs",      "calorie_data" in a2)
    check("Bulk = surplus",            cals_b > cal_b["tdee"], f"{cals_b}>{cal_b['tdee']}")
    check("Different cals from A",     cals_a != cals_b, f"{cals_a} vs {cals_b}")
    check("Different protein from A",  prot_a != prot_b, f"{prot_a}g vs {prot_b}g")
except Exception as e:
    check("User-B analysis runs", False, str(e))
    cals_b, prot_b = 0, 0

# ── Tracking mode ─────────────────────────────────────────────
print("\n[4] Tracking mode: target must equal TDEE")
try:
    a3 = run_full_analysis({
        "age":35, "gender":"male", "weight":80, "height":175,
        "activity_level":"moderate", "goal":"tracking"
    })
    cal_t = a3["calorie_data"]
    check("Goal stored as tracking",  cal_t["goal"] == "tracking")
    check("Target == TDEE",           cal_t["target_calories"] == cal_t["tdee"],
          f"{cal_t['target_calories']} == {cal_t['tdee']}")
except Exception as e:
    check("Tracking mode runs", False, str(e))

# ── Confidence without blood values ───────────────────────────
print("\n[5] Confidence without blood values (should be low)")
try:
    a4 = run_full_analysis({
        "age":30, "gender":"male", "weight":75,
        "height":175, "activity_level":"moderate", "goal":"moderate"
    })
    score = a4["confidence"]["score"]
    check("Score < 50 without blood data", score < 50, f"{score}/100")
except Exception as e:
    check("Confidence without blood runs", False, str(e))

# ── Confidence WITH report data (source_quality boost) ────────
print("\n[6] Confidence WITH report data (data_source=ocr_report => higher)")
try:
    a5 = run_full_analysis({
        "age":45, "gender":"female", "weight":65, "height":160,
        "activity_level":"moderate", "goal":"slim",
        "hemoglobin":11.2, "vitamin_d":18, "vitamin_b12":180,
        "blood_sugar":105, "cholesterol":220, "iron_ferritin":10,
        "data_source":"ocr_report"
    })
    score_full = a5["confidence"]["score"]
    check("Score higher with full blood data", score_full > 50, f"{score_full}/100")
    print(f"     No-blood score: {score} | Full-report score: {score_full}")
except Exception as e:
    check("Full-data confidence runs", False, str(e))

# ── Meal plan determinism ──────────────────────────────────────
print("\n[7] Meal plan: different inputs => different meal plans")
try:
    mp_a = get_demo_meal_plan(a1)
    mp_b = get_demo_meal_plan(a2)
    tips_a = mp_a.get("weekly_variation_tip","")
    tips_b = mp_b.get("weekly_variation_tip","")
    # At minimum the calorie targets in the plan must differ
    target_a = mp_a.get("calorie_targets", {}).get("target_calories", 0)
    target_b = mp_b.get("calorie_targets", {}).get("target_calories", 0)
    check("Meal plans have different calorie targets", target_a != target_b,
          f"{target_a} vs {target_b}")
    check("Meal plan has breakfast meal",  "breakfast" in mp_a.get("meals", {}))
    check("Meal plan has foods_to_avoid",  len(mp_a.get("foods_to_avoid", [])) > 0)
except Exception as e:
    check("Meal plan generation", False, str(e))

# ── Chat deterministic fallback ───────────────────────────────
print("\n[8] Chat: deterministic fallback (no API key needed)")
try:
    from backend.app.services.ai_service import _deterministic_reply
    ctx = {
        "age": 28, "gender": "female", "goal": "slim",
        "target_calories": 1400, "bmi": 22.1, "bmi_category": "Normal",
        "deficiencies": [{"marker":"hemoglobin","status":"low","value":10.5}]
    }
    reply = _deterministic_reply("what should I eat for breakfast?", ctx)
    check("Reply non-empty",          len(reply) > 20)
    check("Reply mentions calories",  any(w in reply.lower() for w in ["kcal","calorie","cal"]))
    print(f"     Reply: {reply[:120]}...")
except Exception as e:
    check("Chat fallback", False, str(e))

# ── Frontend HTML checks ───────────────────────────────────────
print("\n[9] Frontend HTML presence checks")
try:
    front = os.path.join(ROOT, "frontend", "index.html")
    with open(front, encoding="utf-8") as f:
        html = f.read()
    check("index.html in frontend/",          os.path.exists(front))
    check("Contains Tracking Only card",      "Tracking Only" in html)
    check("Contains bva-grid (BvA panel)",    "bva-grid" in html)
    check("Contains conf-bars (breakdown)",   "conf-bars" in html)
    check("Contains biz-card (plan cards)",   "biz-card" in html)
    check("selectPlan() JS function",         "selectPlan" in html)
    check("selectGoal('tracking') wired",     "selectGoal('tracking')" in html)
    check("goal-card-tracking element",       "goal-card-tracking" in html)
    # New sections
    check("Health score gauge CSS",           "health-score-wrap" in html)
    check("Risk cards CSS",                   "risk-grid" in html)
    check("Lifestyle alerts CSS",             "lifestyle-alert" in html)
    check("Budget meal plan CSS",             "budget-meal-grid" in html)
    check("Lifestyle form: budget_inr input", 'id="budget_inr"' in html)
    check("Lifestyle form: smoking select",   'id="smoking"' in html)
except Exception as e:
    check("Frontend HTML checks", False, str(e))

# ── 4 New Engine modules ─────────────────────────────────────
print("\n[11] Risk Prediction Engine")
try:
    from backend.app.core.risk_predictor import predict_health_risks
    defs_test = [
        {"marker":"hemoglobin",   "status":"low",         "priority":"HIGH",   "value":10.5},
        {"marker":"vitamin_d",    "status":"insufficient", "priority":"HIGH",   "value":15},
        {"marker":"vitamin_b12",  "status":"deficient",   "priority":"HIGH",   "value":120},
        {"marker":"blood_sugar_fasting", "status":"prediabetic", "priority":"HIGH", "value":108},
    ]
    risks = predict_health_risks(defs_test)
    check("Returns list",                  isinstance(risks, list))
    check("At least 3 risks detected",     len(risks) >= 3, f"{len(risks)} risks")
    check("First risk is HIGH",            risks[0]["risk_level"] == "HIGH" if risks else False)
    check("Risk has required keys",        all(k in risks[0] for k in ["condition","risk_level","days_to_risk","prevention"]) if risks else False)
    check("Sorted HIGH first",             risks[0]["risk_level"] == "HIGH" if len(risks)>1 else True)
    print(f"     Risks: {[r['condition'][:25] for r in risks[:4]]}")
except Exception as e:
    check("Risk predictor", False, str(e))

print("\n[12] Health Score Engine")
try:
    from backend.app.core.health_score import calculate_health_score
    # Severe deficiencies → low score
    hs_bad = calculate_health_score([
        {"marker":"hemoglobin",  "status":"low",         "priority":"HIGH"},
        {"marker":"vitamin_d",   "status":"insufficient", "priority":"HIGH"},
        {"marker":"vitamin_b12", "status":"deficient",   "priority":"HIGH"},
    ])
    # No deficiencies → high score
    hs_good = calculate_health_score([])
    check("Returns score key",             "score" in hs_bad)
    check("Returns level key",             "level" in hs_bad)
    check("Returns color key",             "color" in hs_bad)
    check("Bad deficiencies = low score",  hs_bad["score"] < 60, f"{hs_bad['score']}/100")
    check("No deficiencies = high score",  hs_good["score"] >= 90, f"{hs_good['score']}/100")
    check("Score is 0-100",                0 <= hs_bad["score"] <= 100)
    print(f"     Bad score: {hs_bad['score']} ({hs_bad['level']}) | Good: {hs_good['score']} ({hs_good['level']})")
except Exception as e:
    check("Health score", False, str(e))

print("\n[13] Personalization Engine")
try:
    from backend.app.core.personalizer import generate_personalized_plan
    profile_veg    = {"diet_type":"vegetarian",   "budget_inr":120, "goal":"slim"}
    profile_nonveg = {"diet_type":"non_vegetarian", "budget_inr":200, "goal":"bulk"}
    defs_iron = [{"marker":"hemoglobin","status":"low","priority":"HIGH"}]
    pp_veg    = generate_personalized_plan(profile_veg, defs_iron)
    pp_nonveg = generate_personalized_plan(profile_nonveg, defs_iron)
    check("Returns meals dict",            "meals" in pp_veg)
    check("Has all 4 meal types",          set(pp_veg["meals"].keys()) >= {"breakfast","lunch","dinner","snacks"})
    check("Within budget (veg ₹120)",      pp_veg["within_budget"] == True, f"cost={pp_veg['total_cost_inr']}")
    check("Deficiency targets tracked",    len(pp_veg.get("deficiency_targets",[])) >= 1)
    check("Different diet = different plan", pp_veg["diet_type"] != pp_nonveg["diet_type"])
    print(f"     Veg: ₹{pp_veg['total_cost_inr']}/{pp_veg['budget_inr']} | Targets: {pp_veg['deficiency_targets']}")
except Exception as e:
    check("Personalizer", False, str(e))

print("\n[14] Lifestyle Analyzer")
try:
    from backend.app.core.lifestyle_analyzer import analyze_lifestyle
    # High-risk lifestyle
    lr_bad = analyze_lifestyle({"smoking": "yes", "drug_use": "yes", "alcohol": "daily"})
    # Clean lifestyle
    lr_good = analyze_lifestyle({"smoking": "no", "drug_use": "no"})
    check("Returns risks list",            "risks" in lr_bad)
    check("Smoking+drugs = HIGH risks",    lr_bad["high_count"] >= 2, f"high={lr_bad['high_count']}")
    check("Clean lifestyle = 0 risks",     lr_good["total_risks"] == 0, f"risks={lr_good['total_risks']}")
    check("Clean = positive habits",       len(lr_good.get("positive_habits",[])) >= 2)
    check("Risk has organ field",          "organ" in lr_bad["risks"][0] if lr_bad["risks"] else True)
    print(f"     Bad: {lr_bad['total_risks']} risks ({lr_bad['high_count']} HIGH) | Good: {lr_good['total_risks']} risks")
except Exception as e:
    check("Lifestyle analyzer", False, str(e))

print("\n[15] Full pipeline: new fields present in run_full_analysis")
try:
    fa = run_full_analysis({
        "age":35, "gender":"male", "weight":80, "height":175,
        "activity_level":"moderate", "goal":"slim",
        "budget_inr":150, "diet_type":"vegetarian",
        "hemoglobin":11.0, "vitamin_b12":150,
        "smoking":"yes", "drug_use":"no"
    })
    check("health_score in output",        "health_score"      in fa)
    check("future_risks in output",        "future_risks"       in fa)
    check("personalized_plan in output",   "personalized_plan"  in fa)
    check("lifestyle_risks in output",     "lifestyle_risks"    in fa)
    check("Smoking triggers lifestyle risk", fa["lifestyle_risks"]["high_count"] >= 1)
    check("Future risks from blood data",   len(fa["future_risks"]) >= 1)
    check("Personalised plan has meals",    "meals" in fa["personalized_plan"])
    print(f"     health_score={fa['health_score']['score']} | risks={len(fa['future_risks'])} | lifestyle_high={fa['lifestyle_risks']['high_count']}")
except Exception as e:
    check("Full pipeline with new fields", False, str(e))

# ── Database path reachable ───────────────────────────────────
print("\n[16] Database")
try:
    from backend.app.api.routes import init_db
    from backend.app.config import Config
    check("DB path configured", bool(Config.DB_PATH))
    check("DB directory exists", os.path.isdir(os.path.dirname(Config.DB_PATH)))
    check("DB file exists",      os.path.exists(Config.DB_PATH))
except Exception as e:
    check("Database check", False, str(e))

# ── Summary ────────────────────────────────────────────────────
print()
print("=" * 60)
passed = sum(1 for ok, _ in results if ok)
total  = len(results)
pct    = round(100 * passed / total) if total else 0
print(f"  RESULT: {passed}/{total} checks passed ({pct}%)")
if passed == total:
    print("  ALL CHECKS PASSED - System is demo-ready!")
else:
    print(f"  {total - passed} check(s) FAILED:")
    for ok, msg in results:
        if not ok:
            print(f"    {msg}")
print("=" * 60)

# Write to file for clean reading
with open("audit_out.txt", "w", encoding="utf-8") as f:
    for _, msg in results:
        f.write(msg + "\n")
    f.write(f"\nRESULT: {passed}/{total} ({pct}%)\n")
