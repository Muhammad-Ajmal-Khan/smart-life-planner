"""
Pakistan Trip Planner Blueprint (app/blueprints/trips.py)
Implements all Module A requirements:
- Public & Authenticated Pakistan Destination Explorer (/destinations, /destinations/<slug>)
- Dynamic Trip Planner creation & editing (/trips/new, /trips/<id>/edit)
- 5-Category Trip Cost Estimator & Travel Option Comparator (/trips/<id>/estimate)
- 1-Click Automatic Budget Optimizer (/trips/<id>/optimize)
- Trip Summary, Feasibility Check, Confirmation workflow & Single-Source Expense Reconciliation (/trips/<id>)
- Downloadable ReportLab Trip Report PDF (/trips/<id>/report.pdf)
"""

from flask import (
    Blueprint,
    Response,
    abort,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)
from app.extensions import db, to_decimal
from app.models.trip import Destination, Trip, TripBudgetItem
from app.services.auth_service import get_current_user, login_required
from app.services.budget_service import parse_client_date
from app.services.pdf_service import generate_trip_report_pdf
from app.services.trip_service import (
    calculate_destination_estimate,
    compute_trip_summary,
    create_trip,
    optimize_trip_budget_to_cap,
    upsert_trip_budget_items,
)

trips_bp = Blueprint("trips", __name__)


@trips_bp.route("/destinations")
def destinations():
    """Public Pakistan Destination Explorer with region filter."""
    region_filter = (request.args.get("region") or "").strip()
    query = Destination.query
    if region_filter:
        query = query.filter(Destination.region == region_filter)
    all_destinations = query.order_by(Destination.name.asc()).all()

    regions = sorted(
        {d.region for d in Destination.query.all()}
    )
    return render_template(
        "trips/destinations.html",
        destinations=all_destinations,
        regions=regions,
        selected_region=region_filter,
    )


@trips_bp.route("/destinations/<slug>")
def destination_detail(slug: str):
    """Detailed view of a Pakistan travel destination with tier & transport cost comparisons."""
    dest = Destination.query.filter_by(slug=slug).first()
    if not dest:
        abort(404)

    days = max(1, int(request.args.get("days") or dest.recommended_days))
    travelers = max(1, int(request.args.get("travelers") or 2))

    tier_comparisons = []
    for style in ("economy", "standard", "comfort"):
        for transport in ("bus", "car", "air"):
            if transport == "air" and to_decimal(dest.transport_air_pkr) <= 0:
                continue
            est = calculate_destination_estimate(dest, days, travelers, style, transport)
            tier_comparisons.append(est)

    return render_template(
        "trips/destination_detail.html",
        destination=dest,
        days=days,
        travelers=travelers,
        tier_comparisons=tier_comparisons,
    )


@trips_bp.route("/trips")
@login_required
def index():
    """List user's trips with optional status filter and feasibility badges."""
    user = get_current_user()
    status_filter = (request.args.get("status") or "").strip().lower()
    query = Trip.query.filter_by(user_id=user.id)
    if status_filter in Trip.VALID_STATUSES:
        query = query.filter_by(status=status_filter)

    user_trips = query.order_by(Trip.created_at.desc()).all()
    trip_summaries = [
        compute_trip_summary(user.id, t.id) for t in user_trips
    ]
    return render_template(
        "trips/index.html",
        trip_summaries=trip_summaries,
        selected_status=status_filter,
    )


@trips_bp.route("/trips/new", methods=["GET", "POST"])
@login_required
def new_trip():
    user = get_current_user()
    destinations_list = Destination.query.order_by(Destination.name.asc()).all()
    preselected_dest = request.args.get("destination", "")

    if request.method == "POST":
        destination_input = request.form.get("destination", "")
        departure_city = request.form.get("departure_city", "Islamabad")
        start_date = request.form.get("start_date", "")
        end_date = request.form.get("end_date", "")
        travelers = request.form.get("travelers", "1")
        travel_style = request.form.get("travel_style", "standard")
        transport_mode = request.form.get("transport_mode", "bus")
        budget_cap = request.form.get("budget_cap", "")
        alert_threshold = request.form.get("alert_threshold_percent", "80")
        notes = request.form.get("notes", "")
        auto_populate = request.form.get("auto_populate_estimates", "1") == "1"

        trip, error = create_trip(
            user_id=user.id,
            destination_input=destination_input,
            budget_cap_raw=budget_cap,
            start_date_str=start_date,
            end_date_str=end_date,
            travelers_raw=travelers,
            travel_style=travel_style,
            transport_mode=transport_mode,
            departure_city=departure_city,
            alert_threshold_raw=alert_threshold,
            status="planned",
            notes=notes,
            auto_populate_estimates=auto_populate,
        )
        if error:
            flash(error, "danger")
            return render_template(
                "trips/form.html",
                trip=None,
                destinations=destinations_list,
                preselected_dest=destination_input,
            ), 400

        flash(
            f"Trip to {trip.destination} created! Review and customize your 5-category cost estimates below.",
            "success",
        )
        return redirect(url_for("trips.estimate", trip_id=trip.id))

    return render_template(
        "trips/form.html",
        trip=None,
        destinations=destinations_list,
        preselected_dest=preselected_dest,
    )


@trips_bp.route("/trips/<trip_id>/edit", methods=["GET", "POST"])
@login_required
def edit_trip(trip_id: str):
    user = get_current_user()
    trip = Trip.query.filter_by(id=trip_id, user_id=user.id).first()
    if not trip:
        abort(404)

    destinations_list = Destination.query.order_by(Destination.name.asc()).all()

    if request.method == "POST":
        dest_name = (request.form.get("destination") or "").strip()
        if len(dest_name) < 2:
            flash("Destination name is required.", "danger")
            return render_template(
                "trips/form.html",
                trip=trip,
                destinations=destinations_list,
                preselected_dest=trip.destination,
            ), 400

        try:
            budget_cap = to_decimal(request.form.get("budget_cap", ""))
            if budget_cap <= 0:
                raise ValueError("Trip budget cap must be greater than PKR 0.00.")
            travelers = int(request.form.get("travelers", trip.travelers))
            if travelers < 1:
                raise ValueError("Travelers must be at least 1.")
            alert_pct = int(
                request.form.get("alert_threshold_percent", trip.alert_threshold_percent)
            )
            if not (1 <= alert_pct <= 100):
                raise ValueError("Alert threshold must be between 1% and 100%.")

            start_str = (request.form.get("start_date") or "").strip()
            end_str = (request.form.get("end_date") or "").strip()
            start_d = parse_client_date(start_str) if start_str else None
            end_d = parse_client_date(end_str) if end_str else None
            if start_d and end_d and end_d < start_d:
                raise ValueError("End date cannot be earlier than start date.")
        except ValueError as exc:
            flash(str(exc), "danger")
            return render_template(
                "trips/form.html",
                trip=trip,
                destinations=destinations_list,
                preselected_dest=trip.destination,
            ), 400

        dest_ref = Destination.query.filter(
            db.or_(
                Destination.slug == dest_name.lower(),
                db.func.lower(Destination.name) == dest_name.lower(),
            )
        ).first()

        trip.destination_id = dest_ref.id if dest_ref else None
        trip.destination = dest_ref.name if dest_ref else dest_name
        trip.departure_city = (request.form.get("departure_city") or "Islamabad").strip()[:80]
        trip.start_date = start_d
        trip.end_date = end_d
        trip.travelers = travelers
        trip.travel_style = request.form.get("travel_style", trip.travel_style)
        trip.transport_mode = request.form.get("transport_mode", trip.transport_mode)
        trip.budget_cap = budget_cap
        trip.alert_threshold_percent = alert_pct
        status_in = (request.form.get("status") or trip.status).lower()
        if status_in in Trip.VALID_STATUSES:
            trip.status = status_in
        trip.notes = (request.form.get("notes") or "").strip() or None

        db.session.commit()
        flash("Trip details updated successfully.", "success")
        return redirect(url_for("trips.detail", trip_id=trip.id))

    return render_template(
        "trips/form.html",
        trip=trip,
        destinations=destinations_list,
        preselected_dest=trip.destination,
    )


@trips_bp.route("/trips/<trip_id>/estimate", methods=["GET", "POST"])
@login_required
def estimate(trip_id: str):
    """5-Category Trip Cost Estimation, Travel Option Comparator, and Feasibility Checker."""
    user = get_current_user()
    trip = Trip.query.filter_by(id=trip_id, user_id=user.id).first()
    if not trip:
        abort(404)

    if request.method == "POST":
        items_dict = {
            cat: request.form.get(f"est_{cat}", "0.00")
            for cat in TripBudgetItem.COST_CATEGORIES
        }
        _updated_trip, error = upsert_trip_budget_items(user.id, trip.id, items_dict)
        if error:
            flash(error, "danger")
        else:
            flash("5-category travel cost estimates saved and feasibility updated.", "success")
            return redirect(url_for("trips.detail", trip_id=trip.id))

    summary = compute_trip_summary(user.id, trip.id)
    return render_template(
        "trips/estimate.html",
        summary=summary,
        cost_categories=TripBudgetItem.COST_CATEGORIES,
    )


@trips_bp.route("/trips/<trip_id>/apply-option", methods=["POST"])
@login_required
def apply_option(trip_id: str):
    """Apply a compared travel tier & transport option directly to the trip's 5-category estimates."""
    user = get_current_user()
    trip = Trip.query.filter_by(id=trip_id, user_id=user.id).first()
    if not trip:
        abort(404)

    style = (request.form.get("travel_style") or trip.travel_style).lower()
    transport = (request.form.get("transport_mode") or trip.transport_mode).lower()

    if style in Trip.VALID_STYLES:
        trip.travel_style = style
    if transport in Trip.VALID_TRANSPORTS:
        trip.transport_mode = transport

    dest_ref = trip.destination_ref
    est = calculate_destination_estimate(
        dest_ref, trip.duration_days, trip.travelers, trip.travel_style, trip.transport_mode
    )
    upsert_trip_budget_items(user.id, trip.id, est["breakdown"])
    flash(
        f"Applied {trip.travel_style.title()} + {trip.transport_mode.upper()} package estimates.",
        "success",
    )
    return redirect(url_for("trips.estimate", trip_id=trip.id))


@trips_bp.route("/trips/<trip_id>/optimize", methods=["POST"])
@login_required
def optimize(trip_id: str):
    """1-Click Automatic Budget Optimizer fitting the 5 travel categories within trip.budget_cap."""
    user = get_current_user()
    trip, error = optimize_trip_budget_to_cap(user.id, trip_id)
    if error or not trip:
        abort(404)

    flash(
        f"Trip budget automatically optimized to fit safely within your PKR {trip.budget_cap:,.2f} cap!",
        "success",
    )
    return redirect(url_for("trips.detail", trip_id=trip.id))


@trips_bp.route("/trips/<trip_id>")
@login_required
def detail(trip_id: str):
    """Trip Summary & Confirmation View with 4 KPI cards, Estimated vs. Actual bars, and linked expenses."""
    user = get_current_user()
    summary = compute_trip_summary(user.id, trip_id)
    if not summary:
        abort(404)
    return render_template("trips/detail.html", summary=summary)


@trips_bp.route("/trips/<trip_id>/confirm", methods=["POST"])
@login_required
def confirm_trip(trip_id: str):
    """Confirm and lock in a saved trip plan or transition its status."""
    user = get_current_user()
    trip = Trip.query.filter_by(id=trip_id, user_id=user.id).first()
    if not trip:
        abort(404)

    new_status = (request.form.get("status") or "").strip().lower()
    if new_status in Trip.VALID_STATUSES:
        trip.status = new_status
    trip.is_confirmed = True
    db.session.commit()
    flash(
        f"Trip to {trip.destination} confirmed (Status: {trip.status.upper()}).",
        "success",
    )
    return redirect(url_for("trips.detail", trip_id=trip.id))


@trips_bp.route("/trips/<trip_id>/delete", methods=["POST"])
@login_required
def delete_trip(trip_id: str):
    """Delete an owned trip while preserving linked monthly expenses via ON DELETE SET NULL."""
    user = get_current_user()
    trip = Trip.query.filter_by(id=trip_id, user_id=user.id).first()
    if not trip:
        abort(404)

    dest_name = trip.destination
    db.session.delete(trip)
    db.session.commit()
    flash(
        f"Trip '{dest_name}' deleted. Any linked expenses remain safely preserved in your monthly ledger.",
        "info",
    )
    return redirect(url_for("trips.index"))


@trips_bp.route("/trips/<trip_id>/report.pdf")
@login_required
def download_trip_pdf(trip_id: str):
    """Generate and download the official Pakistan Trip Itinerary & Budget Report PDF via ReportLab."""
    user = get_current_user()
    summary = compute_trip_summary(user.id, trip_id)
    if not summary:
        abort(404)

    pdf_bytes = generate_trip_report_pdf(user, summary)
    safe_slug = "".join(
        ch if ch.isalnum() else "_" for ch in summary["trip"].destination
    ).strip("_")
    filename = f"Smart_Life_Planner_Trip_Report_{safe_slug}.pdf"
    return Response(
        pdf_bytes,
        mimetype="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
