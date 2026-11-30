"""
Smart Life Planner — Flask Application Factory (app/__init__.py)
Initializes configuration, SQLite database, 9 models, starter seed data,
Jinja2 template filters, blueprints, and error handlers.
"""

import os
from datetime import date
from flask import Flask, render_template
from app.config import CONFIG_MAP
from app.extensions import db, format_pkr
from app.services.auth_service import get_current_user
from app.services.seed_service import seed_initial_data


def create_app(config_name: str | None = None) -> Flask:
    """Create and configure the Flask application instance."""
    app = Flask(__name__)

    env_name = (config_name or os.environ.get("FLASK_ENV") or "development").lower()
    config_cls = CONFIG_MAP.get(env_name, CONFIG_MAP["development"])
    app.config.from_object(config_cls)

    db.init_app(app)

    # Register Jinja2 template filters and context processors
    app.jinja_env.filters["pkr"] = format_pkr

    @app.context_processor
    def inject_global_template_context():
        today = date.today()
        return {
            "current_user": get_current_user(),
            "current_year": today.year,
            "current_month": today.month,
            "today_iso": today.isoformat(),
        }

    # Register modular Flask Blueprints
    from app.blueprints.main import main_bp
    from app.blueprints.auth import auth_bp
    from app.blueprints.budget import budget_bp
    from app.blueprints.trips import trips_bp
    from app.blueprints.api import api_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(budget_bp)
    app.register_blueprint(trips_bp)
    app.register_blueprint(api_bp)

    # Custom error handlers
    @app.errorhandler(404)
    def not_found_error(_error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def internal_error(_error):
        db.session.rollback()
        return render_template("errors/500.html"), 500

    # Create tables & idempotently seed 9 default categories + 12 Pakistan destinations
    with app.app_context():
        from app import models  # noqa: F401
        db.create_all()
        seed_initial_data()

    return app
