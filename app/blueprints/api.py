"""
REST JSON API Blueprint (app/blueprints/api.py)
Provides live JSON endpoints for:
- /api/v1/trip-calculator (Public interactive Pakistan trip cost calculator)
- /api/v1/dashboard/summary (Authenticated live monthly KPIs, alert state & category shares)
- /api/v1/categories (Authenticated default + custom categories)
- /api/v1/trips/<id>/summary (Authenticated trip feasibility & single-source expense reconciliation)
"""

from datetime import date
from flask import Blueprint, jsonify, request
from app.models.trip import Destination
from app.services.auth_service import get_current_user
from app.services.budget_service import (
    compute_monthly_summary,
    create_custom_category,
    get_user_categories,
)
from app.services.trip_service import (
    calculate_destination_estimate,
    compute_trip_summary,
)

api_bp = Blueprint("api", __name__, url_prefix="/api/v1")


@api_bp.route("/trip-calculator")
def trip_calculator():
    """Public live Pakistan Trip Cost Calculator endpoint."""
    slug_or_name = (request.args.get("destination") or "hunza-valley").strip()
    days = max(1, int(request.args.get("days", 5) or 5))
    travelers = max(1, int(request.args.get("travelers", 2) or 2))
    style = (request.args.get("style") or "standard").lower()
    transport = (request.args.get("transport") or "bus").lower()

    dest = Destination.query.filter(
        (Destination.slug == slug_or_name.lower())
        | (Destination.name.ilike(slug_or_name))
    ).first()

    est = calculate_destination_estimate(dest, days, travelers, style, transport)
    return jsonify(
        {
            "destination": dest.name if dest else slug_or_name,
            "region": dest.region if dest else "Pakistan",
            "currency": "PKR",
            "days": est["days"],
            "travelers": est["travelers"],
            "travel_style": est["travel_style"],
            "transport_mode": est["transport_mode"],
            "total_estimated_pkr": f"{est['total_estimated_pkr']:.2f}",
            "per_person_pkr": f"{est['per_person_pkr']:.2f}",
            "breakdown": {k: f"{v:.2f}" for k, v in est["breakdown"].items()},
        }
    )


@api_bp.route("/dashboard/summary")
def dashboard_summary():
    user = get_current_user()
    if not user:
        return jsonify({"error": "Authentication required"}), 401

    today = date.today()
    year = int(request.args.get("year") or today.year)
    month = int(request.args.get("month") or today.month)
    summary = compute_monthly_summary(user.id, year, month)

    return jsonify(
        {
            "year": summary["year"],
            "month": summary["month"],
            "month_name": summary["month_name"],
            "currency": "PKR",
            "has_budget": summary["has_budget"],
            "budget_amount": f"{summary['budget_amount']:.2f}",
            "total_income": f"{summary['total_income']:.2f}",
            "total_spent": f"{summary['total_spent']:.2f}",
            "routine_spent": f"{summary['routine_spent']:.2f}",
            "trip_linked_spent": f"{summary['trip_linked_spent']:.2f}",
            "remaining_budget": f"{summary['remaining_budget']:.2f}",
            "net_savings": (
                f"{summary['net_savings']:.2f}"
                if summary["net_savings"] is not None
                else None
            ),
            "alert_state": summary["alert_state"],
            "alert_threshold_percent": summary["alert_threshold_percent"],
            "utilization_percent": f"{summary['utilization_percent']:.1f}",
            "transaction_count": summary["transaction_count"],
            "category_breakdown": [
                {
                    "category_id": cb["category_id"],
                    "category_name": cb["category_name"],
                    "amount": f"{cb['amount']:.2f}",
                    "share_percent": f"{cb['share_percent']:.1f}",
                }
                for cb in summary["category_breakdown"]
            ],
        }
    )


@api_bp.route("/categories", methods=["GET", "POST"])
def api_categories():
    user = get_current_user()
    if not user:
        return jsonify({"error": "Authentication required"}), 401

    if request.method == "POST":
        payload = request.get_json(silent=True) or {}
        name = payload.get("name") or request.form.get("name") or ""
        cat, error = create_custom_category(user.id, name)
        if error:
            return jsonify({"error": error}), 409
        return (
            jsonify(
                {
                    "id": cat.id,
                    "name": cat.name,
                    "is_default": cat.is_default,
                    "is_active": cat.is_active,
                }
            ),
            201,
        )

    cats = get_user_categories(user.id)
    return jsonify(
        {
            "categories": [
                {
                    "id": c.id,
                    "name": c.name,
                    "is_default": c.is_default,
                    "is_active": c.is_active,
                }
                for c in cats
            ]
        }
    )


@api_bp.route("/trips/<trip_id>/summary")
def api_trip_summary(trip_id: str):
    user = get_current_user()
    if not user:
        return jsonify({"error": "Authentication required"}), 401

    summary = compute_trip_summary(user.id, trip_id)
    if not summary:
        return jsonify({"error": "Trip not found"}), 404

    trip = summary["trip"]
    return jsonify(
        {
            "id": trip.id,
            "destination": trip.destination,
            "status": trip.status,
            "is_confirmed": trip.is_confirmed,
            "currency": "PKR",
            "budget_cap": f"{summary['budget_cap']:.2f}",
            "estimated_total": f"{summary['estimated_total']:.2f}",
            "feasibility_status": summary["feasibility_status"],
            "is_within_budget": summary["is_within_budget"],
            "feasibility_variance": f"{summary['feasibility_variance']:.2f}",
            "actual_spent": f"{summary['actual_spent']:.2f}",
            "remaining_cap": f"{summary['remaining_cap']:.2f}",
            "alert_state": summary["alert_state"],
        }
    )
