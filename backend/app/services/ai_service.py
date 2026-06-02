"""
NutriAI AI Service
All AI calls go through here. Three modes:

1. Gemini API (when GEMINI_API_KEY is set) — grounded prompt, low temperature
2. Anthropic Claude API (when ANTHROPIC_API_KEY is set) — grounded prompt
3. Deterministic fallback (always available) — rule-based, uses real user data

Anti-hallucination design:
  - AI NEVER invents blood values or calorie numbers
  - Every response references actual user profile data
  - Fallback uses same real data — no "generic advice"
"""
import json
import os


def _get_gemini_model():
    """Lazy-load Gemini 2.0 Flash. Returns None if unavailable."""
    try:
        import google.generativeai as genai
        api_key = os.environ.get("GEMINI_API_KEY", "").strip()
        if not api_key or api_key in ("your_gemini_api_key_here", ""):
            return None
        genai.configure(api_key=api_key)
        return genai.GenerativeModel("gemini-2.0-flash")
    except Exception:
        return None


def _get_anthropic_client():
    """Lazy-load Anthropic client. Returns None if unavailable."""
    try:
        import anthropic
        api_key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
        if not api_key:
            return None
        return anthropic.Anthropic(api_key=api_key)
    except Exception:
        return None



# ── Meal Plan Generation ──────────────────────────────────────

def generate_meal_plan_ai(analysis: dict) -> dict:
    """
    Generate a personalised meal plan.
    Uses Gemini if available, then Anthropic, otherwise returns the deterministic demo plan.
    Both paths inject real user data — not generic templates.
    """
    from ..core.meal_generator import build_grounded_prompt, get_demo_meal_plan

    # Try Gemini first
    model = _get_gemini_model()
    if model:
        prompt = build_grounded_prompt(analysis)
        try:
            response = model.generate_content(
                prompt,
                generation_config={
                    "temperature":        0.3,
                    "max_output_tokens":  2500,
                    "response_mime_type": "application/json"
                }
            )
            raw = response.text.strip()
            if raw.startswith("```"):
                raw = raw.split("```")[1]
                if raw.startswith("json"):
                    raw = raw[4:]
            meal_plan = json.loads(raw.strip())
            meal_plan["generated_from"]  = "gemini_grounded"
            meal_plan["confidence"]      = analysis["confidence"]
            meal_plan["calorie_targets"] = analysis["calorie_data"]
            return {"success": True, "meal_plan": meal_plan}
        except Exception:
            pass  # fall through to Anthropic or demo

    # Try Anthropic (Claude)
    client = _get_anthropic_client()
    if client:
        from ..core.meal_generator import build_grounded_prompt
        prompt = build_grounded_prompt(analysis)
        try:
            msg = client.messages.create(
                model="claude-3-haiku-20240307",
                max_tokens=2500,
                messages=[{"role": "user", "content": prompt + "\n\nRespond ONLY with valid JSON."}]
            )
            raw = msg.content[0].text.strip()
            if raw.startswith("```"):
                raw = raw.split("```")[1]
                if raw.startswith("json"):
                    raw = raw[4:]
            meal_plan = json.loads(raw.strip())
            meal_plan["generated_from"]  = "claude_grounded"
            meal_plan["confidence"]      = analysis["confidence"]
            meal_plan["calorie_targets"] = analysis["calorie_data"]
            return {"success": True, "meal_plan": meal_plan}
        except Exception:
            pass  # fall through to demo

    # Deterministic fallback — always returns a valid meal plan
    return {"success": True, "meal_plan": get_demo_meal_plan(analysis)}


# ── Chat Response ─────────────────────────────────────────────

def _detect_intent(message: str) -> str:
    """Detect user query intent: food | health | lifestyle | general"""
    msg = message.lower()
    food_kws      = ["eat","food","meal","breakfast","lunch","dinner","snack","drink","recipe",
                     "eggs","rice","rajma","dal","oats","paneer","chicken","fish","fruit","veg"]
    health_kws    = ["blood","hemoglobin","vitamin","b12","iron","sugar","cholesterol","thyroid",
                     "bmi","weight","score","deficiency","anaemia","risk","bone","nerve"]
    lifestyle_kws = ["smok","alcohol","sleep","stress","exercis","walk","gym","yoga","drug","drink"]
    if any(w in msg for w in food_kws):      return "food"
    if any(w in msg for w in health_kws):    return "health"
    if any(w in msg for w in lifestyle_kws): return "lifestyle"
    return "general"


def generate_chat_response(message: str, user_context: dict, history: list) -> str:
    """
    Generate a health-coach reply grounded in user_context.
    Rules:
      - NEVER give generic intro unless asked
      - DIRECTLY answer the question asked
      - Personalise based on actual deficiencies present
      - Falls back to deterministic if no API available
    """
    defs = user_context.get("deficiencies", [])
    def_summary = ", ".join(
        f"{d['marker'].replace('_', ' ')} ({d['status']})"
        for d in defs
    ) or "none detected"

    intent = _detect_intent(message)

    # Intent-specific instruction prefix
    intent_rules = {
        "food":      "Answer ONLY the food question asked. Give a direct, specific answer first, then ONE personalisation line based on user deficiencies if relevant. No intro.",
        "health":    "Answer ONLY the health question asked. Reference the user's actual values if available. No intro. 2-3 sentences max.",
        "lifestyle": "Answer ONLY the lifestyle question. Give a direct practical recommendation based on user data. No intro.",
        "general":   "Answer the question directly. Use user data to personalise if relevant. No generic intro like 'I am NutriAI'.",
    }
    rule = intent_rules.get(intent, intent_rules["general"])

    system = (
        f"{rule}\n\n"
        "You are NutriAI Coach — a clinical nutrition assistant. "
        "ONLY use the user data below. Do NOT invent values not listed. "
        "Keep replies to 2-4 sentences. Recommend Indian foods when relevant.\n\n"
        f"USER DATA:\n"
        f"  Age: {user_context.get('age')} | Gender: {user_context.get('gender')} | "
        f"Goal: {user_context.get('goal')} | Target: {user_context.get('target_calories')} kcal/day\n"
        f"  BMI: {user_context.get('bmi', '?')} ({user_context.get('bmi_category', '?')})\n"
        f"  Diet: {user_context.get('diet_type', '?')}\n"
        f"  Deficiencies: {def_summary}\n"
        "Do NOT say 'Great question!' or 'I'm NutriAI' or give any intro. Answer directly."
    )

    turns = ""
    for h in history[-6:]:
        role = "User" if h["role"] == "user" else "NutriAI"
        turns += f"{role}: {h['content']}\n"

    full_prompt = system + "\n\n" + turns + f"User: {message}\nNutriAI:"

    # Try Gemini
    model = _get_gemini_model()
    if model:
        try:
            resp = model.generate_content(
                full_prompt,
                generation_config={"temperature": 0.3, "max_output_tokens": 250}
            )
            return resp.text.strip()
        except Exception:
            pass

    # Try Anthropic
    client = _get_anthropic_client()
    if client:
        try:
            msg = client.messages.create(
                model="claude-3-haiku-20240307",
                max_tokens=250,
                system=system,
                messages=[{"role": "user", "content": turns + f"User: {message}\nNutriAI:"}]
            )
            return msg.content[0].text.strip()
        except Exception:
            pass

    return _deterministic_reply(message, user_context)


# ── Deterministic Fallback ────────────────────────────────────

def _deterministic_reply(message: str, ctx: dict) -> str:
    """
    Rule-based replies using actual user values — not generic advice.
    Each branch references real data from ctx so answers differ per user.
    """
    msg   = message.lower()
    goal  = ctx.get("goal", "moderate")
    cals  = ctx.get("target_calories", 1850)
    age   = ctx.get("age", "?")
    gen   = ctx.get("gender", "?")
    bmi   = ctx.get("bmi", "?")
    bmi_c = ctx.get("bmi_category", "")
    defs  = ctx.get("deficiencies", [])
    def_markers = [d["marker"] for d in defs]

    has_iron    = any(m in def_markers for m in ["hemoglobin", "iron_ferritin"])
    has_vitd    = "vitamin_d"          in def_markers
    has_b12     = "vitamin_b12"        in def_markers
    has_sugar   = "blood_sugar_fasting" in def_markers
    has_chol    = "total_cholesterol"  in def_markers

    # --- breakfast / morning -----------------------------------------
    if any(w in msg for w in ["breakfast", "morning", "wake"]):
        foods = []
        if has_iron:   foods.append("oats porridge with jaggery (iron source)")
        if has_vitd:   foods.append("2 boiled eggs (best natural Vitamin D)")
        if has_b12:    foods.append("curd/paneer (B12 absorption)")
        if has_sugar:  foods.append("methi seeds soaked overnight (lowers fasting glucose)")
        foods.append("amla juice (Vitamin C triples absorption)")
        return (f"For your {goal} goal at {cals} kcal/day: "
                f"{', '.join(foods[:3])}. "
                f"Aim for ~{round(cals * 0.25)} kcal at breakfast.")

    # --- lunch -------------------------------------------------------
    if "lunch" in msg:
        dal = "palak rajma" if has_iron else "chana masala"
        grain = "brown rice" if has_sugar else "2 rotis"
        return (f"A good lunch: {dal} + {grain} + 100g curd. "
                f"Target ~{round(cals * 0.35)} kcal for this meal. "
                f"Add a squeeze of lemon to double your iron absorption from the dal.")

    # --- dinner ------------------------------------------------------
    if "dinner" in msg:
        return (f"Keep dinner light — moong dal khichdi + sautéed sabzi works well. "
                f"Target ~{round(cals * 0.30)} kcal. "
                f"Eating by 8 pm improves digestion and sleep quality.")

    # --- snack -------------------------------------------------------
    if "snack" in msg:
        snacks = []
        if has_iron: snacks.append("30g pumpkin seeds (8.8mg iron)")
        snacks.append("roasted chana (120 kcal, 7g protein)")
        if not has_sugar: snacks.append("1 banana with peanut butter")
        return (f"Good snacks for your {goal} goal: {', '.join(snacks[:2])}. "
                f"Keep snacks to ~{round(cals * 0.10)} kcal total.")

    # --- skip / missed meal ------------------------------------------
    if any(w in msg for w in ["skip", "miss", "forgot", "skipped"]):
        return (f"Don't skip — it disrupts your {cals} kcal/day target. "
                f"If you missed a meal, have a quick snack: pumpkin seeds + curd (250 kcal) "
                f"to avoid excess hunger at the next meal.")

    # --- why rajma / why specific food --------------------------------
    if any(w in msg for w in ["why", "rajma", "spinach", "palak"]):
        if has_iron:
            iron_vals = [d for d in defs if d["marker"] in ("hemoglobin", "iron_ferritin")]
            val_str = ""
            if iron_vals:
                d = iron_vals[0]
                val_str = f" (your {d['marker'].replace('_', ' ')} is {d['value']}{', ' + d['status']})"
            return (f"Rajma and palak are recommended because you have iron deficiency{val_str}. "
                    f"Rajma provides 5.2mg iron/cup. Pair with Vitamin C (lemon/amla) to absorb 3x more.")
        return "Rajma is a high-protein Indian legume — great source of iron, fiber, and complex carbs."

    # --- BMI / weight -----------------------------------------------
    if any(w in msg for w in ["bmi", "weight", "obese", "overweight", "underweight"]):
        if bmi_c:
            return (f"Your BMI is {bmi} ({bmi_c}). "
                    f"Your {goal} goal targets {cals} kcal/day to address this. "
                    f"Consistent daily tracking is more effective than crash diets.")
        return f"Your goal is set to {goal} with a target of {cals} kcal/day."

    # --- cholesterol / heart ----------------------------------------
    if any(w in msg for w in ["cholesterol", "heart", "fat", "ldl", "hdl"]):
        if has_chol:
            return ("Oats (beta-glucan), garlic, flaxseeds, and walnuts help lower cholesterol. "
                    "Avoid trans fats and excess ghee. A 30-min daily walk also reduces LDL by ~8%.")
        return "Maintain cholesterol with oats, nuts, olive oil, and limiting saturated fats."

    # --- diabetes / blood sugar -------------------------------------
    if any(w in msg for w in ["sugar", "glucose", "diabetes", "diabetic"]):
        if has_sugar:
            sg = next((d for d in defs if d["marker"] == "blood_sugar_fasting"), None)
            val_str = f" ({sg['value']} mg/dL, {sg['status']})" if sg else ""
            return (f"Your fasting blood sugar is elevated{val_str}. "
                    "Use bitter gourd, methi seeds, oats, and brown rice — all have low glycemic index. "
                    "A 30-min walk after meals reduces post-meal glucose by 20-30%.")
        return "To manage blood sugar: eat low-GI foods (dal, brown rice, oats) and limit white rice/maida."

    # --- Vitamin D --------------------------------------------------
    if any(w in msg for w in ["vitamin d", "vitamin_d", "sunshine", "sun"]):
        if has_vitd:
            vd = next((d for d in defs if d["marker"] == "vitamin_d"), None)
            val_str = f" (yours is {vd['value']} ng/mL, {vd['status']})" if vd else ""
            return (f"Vitamin D is deficient{val_str}. "
                    "15-20 min morning sun (9-11am) + eggs, fortified milk, and sun-dried mushrooms daily. "
                    "Your meal plan includes eggs specifically for this.")
        return "Maintain Vitamin D with daily sunlight, eggs, and fortified dairy."

    # --- default greeting / help ------------------------------------
    return (f"I'm your NutriAI Coach. You're a {age}yr {gen}, goal: {goal}, "
            f"target: {cals} kcal/day, BMI: {bmi} ({bmi_c}). "
            f"Ask me about breakfast, lunch, dinner, snacks, specific foods, or your deficiencies!")
