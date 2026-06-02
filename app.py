"""
NutriAI — Alternative Entry Point
Allows running with: python app.py
Delegates to the modular backend factory.
"""
import os
import sys

# Ensure the Na folder is on the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from backend.app import create_app

app = create_app()

if __name__ == '__main__':
    port  = int(os.environ.get('PORT', 5000))
    debug = os.environ.get('DEBUG', 'True').lower() == 'true'
    print(f"🚀 NutriAI starting on http://localhost:{port}")
    app.run(debug=debug, port=port)
