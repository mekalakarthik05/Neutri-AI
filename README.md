# NutriAI — Clinical Nutrition Intelligence Platform

> Personalised Indian meal plans driven by blood report science, not generic advice.

---

## 🚀 Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Configure API key (optional — works without it in demo mode)
# Edit .env and set ANTHROPIC_API_KEY or GEMINI_API_KEY

# 3. Run
python run.py
# → http://localhost:5000
```

---

## 📁 Project Structure

```
Na/
├── run.py                          ← Entry point
├── audit_test.py                   ← Full system audit (python audit_test.py)
├── requirements.txt
├── .env                            ← API keys (ANTHROPIC_API_KEY, GEMINI_API_KEY)
├── README.md
│
├── frontend/
│   ├── index.html                  ← Full SPA (all UI logic inline)
│   └── styles.css                  ← Global stylesheet
│
└── backend/
    ├── __init__.py
    └── app/
        ├── __init__.py             ← Flask app factory (create_app)
        ├── config.py               ← Config from .env
        ├── extensions.py           ← Flask-CORS
        │
        ├── api/
        │   └── routes.py           ← All Flask routes + DB init
        │
        ├── core/
        │   ├── analyser.py         ← WHO/ICMR blood analysis + BMI
        │   ├── confidence.py       ← 4-factor confidence scoring
        │   ├── deficiency_map.py   ← Food recommendations per deficiency
        │   ├── meal_generator.py   ← Grounded AI prompt builder
        │   └── who_ranges.py       ← WHO/ICMR reference ranges
        │
        ├── services/
        │   ├── ai_service.py       ← Gemini → Anthropic → Fallback
        │   ├── chatbot.py          ← Chat reply wrapper
        │   └── ocr_engine.py       ← PDF blood report extraction
        │
        └── database/
            ├── db.sqlite3          ← SQLite database
            └── uploads/            ← Temp PDF uploads (auto-deleted)
```

---

## 🔑 API Keys

The system runs in **Demo Mode** without any API key (deterministic rule-based AI).

| Key | Provider | Used for |
|-----|----------|----------|
| `ANTHROPIC_API_KEY` | Anthropic Claude | Meal plan + chat (primary) |
| `GEMINI_API_KEY` | Google Gemini | Meal plan + chat (alternative) |

Priority: Gemini → Anthropic → Demo fallback

Set in `.env`:
```
ANTHROPIC_API_KEY=sk-ant-...
GEMINI_API_KEY=your_key_here
```

---

## 🌐 API Reference

| Method | Route | Description |
|--------|-------|-------------|
| `GET`  | `/` | Serve frontend SPA |
| `GET`  | `/api/health` | Health check + key status |
| `POST` | `/api/onboard` | Create/get user |
| `POST` | `/api/analyse` | Full health analysis + meal plan |
| `POST` | `/api/chat` | AI coach chat |
| `POST` | `/upload_report` | PDF blood report OCR |
| `POST` | `/api/log` | Log daily meals/calories |
| `GET`  | `/api/dashboard/<user_id>` | Dashboard data |
| `GET`  | `/api/history/<user_id>` | Full tracking history |

### `/api/analyse` — key request fields

```json
{
  "age": 28, "gender": "female", "weight": 58, "height": 162,
  "activity_level": "sedentary",
  "diet_type": "vegetarian",
  "goal": "slim",
  "hemoglobin": 10.5, "vitamin_d": 15, "blood_sugar": 98,
  "vitamin_b12": null, "cholesterol": null
}
```

**Goal options:** `slim` | `moderate` | `bulk` | `tracking`

---

## 🎯 Key Features

### 1. Clinical Analysis Engine
- WHO/ICMR blood reference ranges
- BMI auto-classification (Underweight / Normal / Overweight / Obese)
- Deficiency flagging with severity levels (HIGH / MEDIUM / LOW)

### 2. 4-Factor Confidence Score
| Factor | Max | What it measures |
|--------|-----|-----------------|
| Completeness | 40 | Blood markers + profile fields provided |
| Source Quality | 25 | OCR report > manual entry |
| Consistency | 20 | BMI, nutrient data validity |
| Coverage | 15 | % of WHO markers provided |

No blood data → ~35/100 | Full report → up to 89+/100

### 3. AI Meal Generation (Anti-Hallucination)
- AI receives pre-analysed real user data — not allowed to guess
- Different users → verifiably different outputs
- Tracking-Only mode → target = TDEE exactly (no deficit/surplus)

### 4. PDF Report OCR
- Supports PyMuPDF (primary) + pdfplumber (fallback)
- Handles Indian lab report formats (space-aligned + colon-separated)
- Auto-fills form fields from uploaded report

### 5. Frontend Features
- **Before vs After panel**: Typical Indian Diet vs NutriAI Plan
- **Confidence breakdown**: 4 animated bars with per-factor scores
- **Goal selector**: Slim / Maintain / Bulk / **Tracking Only**
- **Business model**: 3 clickable plan cards (Free / Pro / B2B) with detail panel

---

## 🧪 Run Audit Test

```bash
python audit_test.py
# Runs 39 logic checks covering all features
# No server or network required
# Expected: 39/39 (100%)
```

---

## 📦 Dependencies

```
flask>=3.0
flask-cors
anthropic          ← Claude API
google-generativeai ← Gemini API (optional)
PyMuPDF            ← PDF extraction
python-dotenv
requests
```
