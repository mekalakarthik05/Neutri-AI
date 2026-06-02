"""
NutriAI Configuration
Loads values from .env file and provides defaults
"""
import os
from dotenv import load_dotenv

# Load .env from the project root (Na folder)
_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
load_dotenv(os.path.join(_root, '.env'))


class Config:
    """Application configuration"""
    SECRET_KEY = os.environ.get('SECRET_KEY', 'nutriai-dev-key-2024')
    GEMINI_API_KEY = os.environ.get('GEMINI_API_KEY', '')
    DEBUG = os.environ.get('DEBUG', 'True').lower() == 'true'

    # Database — relative to project root
    DB_PATH = os.path.join(_root, os.environ.get('DB_PATH', 'backend/app/database/db.sqlite3'))

    # Ensure database directory exists
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
