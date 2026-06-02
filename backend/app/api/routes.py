"""
NutriAI API Routes
All Flask routes for the application — enhanced with PDF upload, tracking history, etc.
"""
import os
import json
import sqlite3
import tempfile
from datetime import datetime, date

from flask import Blueprint, request, jsonify, send_from_directory, current_app

from ..core.analyser import run_full_analysis
from ..services.ai_service import generate_meal_plan_ai
from ..services.chatbot import get_chat_reply
from ..services.ocr_engine import extract_from_pdf, save_uploaded_pdf
from ..config import Config

bp = Blueprint('api', __name__)


# ─── DATABASE SETUP ────────────────────────────────────────────────────────────

def init_db():
    """Initialize SQLite database with all required tables"""
    os.makedirs(os.path.dirname(Config.DB_PATH), exist_ok=True)
    conn = sqlite3.connect(Config.DB_PATH)
    c = conn.cursor()

    c.execute("""CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT, email TEXT UNIQUE,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )""")

    c.execute("""CREATE TABLE IF NOT EXISTS health_profiles (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER, profile_data TEXT,
        analysis_result TEXT, meal_plan TEXT,
        confidence_score INTEGER,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(user_id) REFERENCES users(id)
    )""")

    c.execute("""CREATE TABLE IF NOT EXISTS daily_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER, log_date TEXT,
        meals_eaten TEXT, calories_consumed INTEGER,
        actions_completed TEXT, notes TEXT,
        weight_kg REAL,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(user_id) REFERENCES users(id)
    )""")

    c.execute("""CREATE TABLE IF NOT EXISTS chat_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER, role TEXT, content TEXT,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(user_id) REFERENCES users(id)
    )""")

    conn.commit()
    conn.close()


def get_db():
    conn = sqlite3.connect(Config.DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


# ─── STATIC / FRONTEND ────────────────────────────────────────────────────────

@bp.route("/")
def index():
    """Serve the frontend SPA"""
    root_dir  = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
    front_dir = os.path.join(root_dir, 'frontend')
    return send_from_directory(front_dir, "index.html")


@bp.route("/<path:filename>")
def static_files(filename):
    """Serve static assets from frontend/ folder"""
    root_dir  = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
    front_dir = os.path.join(root_dir, 'frontend')
    return send_from_directory(front_dir, filename)



# ─── USER ONBOARDING ──────────────────────────────────────────────────────────

@bp.route("/api/onboard", methods=["POST"])
def onboard():
    """Create or get user"""
    data = request.json or {}
    conn = get_db()
    try:
        conn.execute("INSERT OR IGNORE INTO users (name, email) VALUES (?,?)",
                     (data.get("name", "User"), data.get("email", "user@nutriai.com")))
        conn.commit()
        user = conn.execute("SELECT * FROM users WHERE email=?",
                            (data.get("email", "user@nutriai.com"),)).fetchone()
        return jsonify({"success": True, "user_id": user["id"], "name": user["name"]})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500
    finally:
        conn.close()


# ─── CORE ANALYSIS ─────────────────────────────────────────────────────────────

@bp.route("/api/analyse", methods=["POST"])
def analyse():
    """
    Core route — runs full analysis pipeline:
    1. WHO/ICMR data analysis
    2. Calorie calculation (Mifflin-St Jeor)
    3. 4-factor confidence score
    4. Deficiency severity levels
    5. AI meal generation (grounded in real data)
    6. Trust analysis
    """
    data    = request.json or {}
    user_id = data.get("user_id", 1)

    try:
        # Step 1-6: Run our real data engine
        analysis = run_full_analysis(data)

        # Step 7: Generate meal plan via AI (with real data context)
        meal_result = generate_meal_plan_ai(analysis)

        if not meal_result["success"]:
            return jsonify({"success": False, "error": meal_result.get("error")}), 500

        # Step 8: Save to DB
        conn = get_db()
        try:
            conn.execute("""INSERT INTO health_profiles
                (user_id, profile_data, analysis_result, meal_plan, confidence_score)
                VALUES (?,?,?,?,?)""",
                (user_id,
                 json.dumps(data),
                 json.dumps(analysis),
                 json.dumps(meal_result["meal_plan"]),
                 analysis["confidence"]["score"]))
            conn.commit()
        finally:
            conn.close()

        return jsonify({
            "success":          True,
            "analysis":         analysis,
            "meal_plan":        meal_result["meal_plan"],
            "confidence":       analysis["confidence"],
            "trust_analysis":   analysis["trust_analysis"],
            "severity_levels":  analysis["severity_levels"]
        })

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


# ─── PDF REPORT UPLOAD ────────────────────────────────────────────────────────

@bp.route("/upload_report", methods=["POST"])
def upload_report():
    """
    Accept PDF blood report and extract health values via OCR
    Returns extracted values for auto-filling the form
    """
    if 'file' not in request.files:
        return jsonify({"success": False, "error": "No file uploaded"}), 400

    file = request.files['file']
    if not file.filename:
        return jsonify({"success": False, "error": "No file selected"}), 400

    if not file.filename.lower().endswith('.pdf'):
        return jsonify({"success": False, "error": "Only PDF files are accepted"}), 400

    try:
        # Save to temp directory inside project
        root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
        upload_dir = os.path.join(root_dir, 'backend', 'app', 'database', 'uploads')
        filepath = save_uploaded_pdf(file, upload_dir)

        # Extract values
        result = extract_from_pdf(filepath)

        # Clean up the uploaded file
        try:
            os.remove(filepath)
        except OSError:
            pass

        if result["success"]:
            return jsonify({
                "success": True,
                "extracted": result["extracted"],
                "markers_found": result["markers_found"],
                "message": f"Extracted {result['markers_found']} markers from your report",
                "data_source": "ocr_report"
            })
        else:
            return jsonify({
                "success": False,
                "error": result["error"],
                "extracted": {},
                "markers_found": 0
            }), 422

    except Exception as e:
        return jsonify({"success": False, "error": f"Error processing file: {str(e)}"}), 500


# ─── AI CHAT ──────────────────────────────────────────────────────────────────

@bp.route("/api/chat", methods=["POST"])
def chat():
    """AI coach chat with user context — anti-hallucination design"""
    data    = request.json or {}
    user_id = data.get("user_id", 1)
    message = data.get("message", "")

    conn = get_db()
    try:
        # Get chat history
        history_rows = conn.execute(
            "SELECT role, content FROM chat_history WHERE user_id=? ORDER BY created_at DESC LIMIT 12",
            (user_id,)).fetchall()
        history = [{"role": r["role"], "content": r["content"]} for r in reversed(history_rows)]

        # Get user context from latest profile
        profile_row = conn.execute(
            "SELECT profile_data, analysis_result FROM health_profiles WHERE user_id=? ORDER BY created_at DESC LIMIT 1",
            (user_id,)).fetchone()

        user_context = {}
        if profile_row:
            profile  = json.loads(profile_row["profile_data"])
            analysis = json.loads(profile_row["analysis_result"])
            cal      = analysis.get("calorie_data", {})
            user_context = {
                "age":            profile.get("age"),
                "gender":         profile.get("gender"),
                "goal":           cal.get("goal", "moderate"),
                "target_calories": cal.get("target_calories", 1850),
                "bmi":            cal.get("bmi"),
                "bmi_category":   cal.get("bmi_category", ""),
                "deficiencies":   analysis.get("blood_analysis", {}).get("deficiencies", [])
            }

        # Get AI response
        response = get_chat_reply(message, user_context, history)

        # Save to history
        conn.execute("INSERT INTO chat_history (user_id, role, content) VALUES (?,?,?)",
                     (user_id, "user", message))
        conn.execute("INSERT INTO chat_history (user_id, role, content) VALUES (?,?,?)",
                     (user_id, "assistant", response))
        conn.commit()

        return jsonify({"success": True, "response": response})
    except Exception as e:
        return jsonify({"success": True, "response": "I'm having trouble right now. Please try again."})
    finally:
        conn.close()


# ─── DASHBOARD ─────────────────────────────────────────────────────────────────

@bp.route("/api/dashboard/<int:user_id>", methods=["GET"])
def dashboard(user_id):
    """Returns dashboard data: progress, trends, health score"""
    conn = get_db()
    try:
        profiles = conn.execute(
            "SELECT * FROM health_profiles WHERE user_id=? ORDER BY created_at DESC LIMIT 10",
            (user_id,)).fetchall()
        logs = conn.execute(
            "SELECT * FROM daily_logs WHERE user_id=? ORDER BY log_date DESC LIMIT 30",
            (user_id,)).fetchall()

        calorie_trend = []
        for log in reversed(logs):
            calorie_trend.append({
                "date": log["log_date"],
                "calories": log["calories_consumed"] or 0,
                "weight": log["weight_kg"]
            })

        latest_profile = None
        latest_analysis = None
        if profiles:
            latest_profile  = json.loads(profiles[0]["profile_data"])
            latest_analysis = json.loads(profiles[0]["analysis_result"])

        # Health score: composite of confidence + streak + calorie adherence
        streak = len([log for log in logs if log["calories_consumed"]])
        conf_score = 50
        if latest_analysis and "confidence" in latest_analysis:
            conf_score = latest_analysis["confidence"]["score"]
        health_score = min(100, conf_score + min(20, streak * 2))

        return jsonify({
            "success":           True,
            "calorie_trend":     calorie_trend,
            "health_score":      health_score,
            "streak_days":       streak,
            "latest_analysis":   latest_analysis,
            "total_days_tracked": len(logs),
            "confidence":        latest_analysis["confidence"] if latest_analysis else None
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500
    finally:
        conn.close()


# ─── DAILY LOGGING ─────────────────────────────────────────────────────────────

@bp.route("/api/log", methods=["POST"])
def log_daily():
    """Log today's meals, calories, actions, weight"""
    data = request.json or {}
    conn = get_db()
    try:
        conn.execute("""INSERT OR REPLACE INTO daily_logs
            (user_id, log_date, meals_eaten, calories_consumed, actions_completed, weight_kg, notes)
            VALUES (?,?,?,?,?,?,?)""",
            (data.get("user_id", 1),
             data.get("date", str(date.today())),
             json.dumps(data.get("meals_eaten", [])),
             data.get("calories_consumed", 0),
             json.dumps(data.get("actions_completed", [])),
             data.get("weight_kg"),
             data.get("notes", "")))
        conn.commit()
        return jsonify({"success": True, "message": "Day logged successfully"})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500
    finally:
        conn.close()


@bp.route("/api/log/<int:log_id>", methods=["PUT"])
def edit_log(log_id):
    """Edit an existing daily log entry"""
    data = request.json or {}
    conn = get_db()
    try:
        conn.execute("""UPDATE daily_logs SET
            meals_eaten=?, calories_consumed=?, actions_completed=?, weight_kg=?, notes=?
            WHERE id=?""",
            (json.dumps(data.get("meals_eaten", [])),
             data.get("calories_consumed", 0),
             json.dumps(data.get("actions_completed", [])),
             data.get("weight_kg"),
             data.get("notes", ""),
             log_id))
        conn.commit()
        return jsonify({"success": True, "message": "Log updated successfully"})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500
    finally:
        conn.close()


# ─── HISTORY ───────────────────────────────────────────────────────────────────

@bp.route("/api/history/<int:user_id>", methods=["GET"])
def get_history(user_id):
    """Get full tracking history for a user"""
    conn = get_db()
    try:
        logs = conn.execute(
            "SELECT * FROM daily_logs WHERE user_id=? ORDER BY log_date DESC LIMIT 90",
            (user_id,)).fetchall()

        profiles = conn.execute(
            "SELECT id, confidence_score, created_at FROM health_profiles WHERE user_id=? ORDER BY created_at DESC LIMIT 20",
            (user_id,)).fetchall()

        history = {
            "daily_logs": [{
                "id": log["id"],
                "date": log["log_date"],
                "calories": log["calories_consumed"] or 0,
                "weight": log["weight_kg"],
                "actions": json.loads(log["actions_completed"] or "[]"),
                "notes": log["notes"] or ""
            } for log in logs],
            "analyses": [{
                "id": p["id"],
                "confidence": p["confidence_score"],
                "date": p["created_at"]
            } for p in profiles],
            "total_entries": len(logs)
        }

        return jsonify({"success": True, "history": history})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500
    finally:
        conn.close()


# ─── HEALTH CHECK ──────────────────────────────────────────────────────────────

@bp.route("/api/health", methods=["GET"])
def health_check():
    """Health check endpoint"""
    gemini_key = os.environ.get("GEMINI_API_KEY", "")
    anthropic_key = os.environ.get("ANTHROPIC_API_KEY", "")
    has_gemini  = bool(gemini_key)    and gemini_key    != "your_gemini_api_key_here"
    has_anthropic = bool(anthropic_key) and anthropic_key != ""
    return jsonify({
        "status": "ok",
        "version": "2.0",
        "api_key_configured": has_gemini or has_anthropic,
        "gemini_key":    has_gemini,
        "anthropic_key": has_anthropic,
        "database": os.path.exists(Config.DB_PATH)
    })
