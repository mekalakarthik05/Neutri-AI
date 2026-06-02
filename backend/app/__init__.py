"""
NutriAI — Flask Application Factory
"""
import os
from flask import Flask
from .config import Config
from .extensions import cors


def create_app():
    """Create and configure the Flask application"""
    # Resolve the frontend folder (Na/frontend)
    root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
    frontend_dir = os.path.join(root_dir, 'frontend')

    app = Flask(
        __name__,
        static_folder=frontend_dir,
        static_url_path=''
    )
    app.config.from_object(Config)

    # Init extensions
    cors.init_app(app)

    # Init database
    from .api.routes import init_db
    with app.app_context():
        init_db()

    # Register routes blueprint
    from .api.routes import bp
    app.register_blueprint(bp)

    return app
