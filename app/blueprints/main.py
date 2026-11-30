"""
Public Homepage, About & Health Check Blueprint (app/blueprints/main.py)
Exposes public destination overview and quick calculators without exposing private user data.
"""

from flask import Blueprint, jsonify, render_template
from sqlalchemy import text
from app.extensions import db
from app.models.budget import Category
from app.models.trip import Destination

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def index():
    """Public landing homepage showcasing featured Pakistan destinations & live calculator."""
    destinations = Destination.query.order_by(Destination.name.asc()).all()
    featured_destinations = destinations[:6]
    default_categories = (
        Category.query.filter(Category.user_id.is_(None))
        .order_by(Category.name.asc())
        .all()
    )
    return render_template(
        "main/index.html",
        destinations=destinations,
        featured_destinations=featured_destinations,
        default_categories=default_categories,
    )


@main_bp.route("/about")
def about():
    """About page detailing architecture, zero double-counting ledger, and system scope."""
    destinations_count = Destination.query.count()
    default_categories = (
        Category.query.filter(Category.user_id.is_(None))
        .order_by(Category.name.asc())
        .all()
    )
    return render_template(
        "main/about.html",
        destinations_count=destinations_count,
        default_categories=default_categories,
    )


@main_bp.route("/health")
@main_bp.route("/api/v1/health")
def health():
    """Public health check verifying Flask application and SQLite database connectivity."""
    try:
        db.session.execute(text("SELECT 1"))
        db_status = "healthy"
    except Exception:
        db_status = "unhealthy"
    return jsonify(
        {
            "status": "ok" if db_status == "healthy" else "degraded",
            "app": "Smart Life Planner",
            "database": db_status,
            "currency": "PKR",
        }
    ), (200 if db_status == "healthy" else 503)
