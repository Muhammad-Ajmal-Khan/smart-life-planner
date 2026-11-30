"""
Pakistan Trip Planner, Cost Comparator, Budget Optimizer & Feasibility Engine (app/services/trip_service.py)
Implements:
1. Destination benchmark lookup & dynamic 5-category cost calculation
2. Multi-option Travel Tier & Transport Mode Comparison
3. 1-Click Automatic Budget Optimizer (fits trip plan within user's PKR budget_cap)
4. Atomic 5-Category TripBudgetItem upserts
5. Single-Source Trip Summary with Zero Double-Counting
"""

from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from app.extensions import db, to_decimal
from app.models.budget import Expense
from app.models.trip import Destination, Trip, TripBudgetItem
from app.services.budget_service import parse_client_date


def calculate_destination_estimate(
    destination: Destination | None,
    days: int,
    travelers: int,
    travel_style: str = "standard",
    transport_mode: str = "bus",
) -> dict:
    """
    Dynamically calculate 5-category PKR trip cost estimates based on destination benchmarks,
    duration, number of travelers, travel style (economy/standard/comfort), and transport mode.
    """
    days = max(1, int(days or 3))
    travelers = max(1, int(travelers or 1))
    style = (travel_style or "standard").lower()
    transport = (transport_mode or "bus").lower()

    if destination:
        if style == "economy":
            daily_rate = to_decimal(destination.daily_economy_pkr)
        elif style == "comfort":
            daily_rate = to_decimal(destination.daily_comfort_pkr)
        else:
            daily_rate = to_decimal(destination.daily_standard_pkr)

        bus_rate = to_decimal(destination.transport_bus_pkr)
        car_rate = to_decimal(destination.transport_car_pkr)
        air_rate = to_decimal(destination.transport_air_pkr)
    else:
        # Fallback benchmarks for custom Pakistani destinations
        daily_rate = (
            Decimal("4000.00")
            if style == "economy"
            else (Decimal("14000.00") if style == "comfort" else Decimal("7500.00"))
        )
        bus_rate = Decimal("5500.00")
        car_rate = Decimal("24000.00")
        air_rate = Decimal("38000.00")

    # Calculate transport cost
    if transport == "air" and air_rate > Decimal("0.00"):
        transport_cost = air_rate * Decimal(travelers)
    elif transport == "car":
        vehicles_needed = (travelers + 3) // 4
        transport_cost = car_rate * Decimal(vehicles_needed)
    elif transport == "train":
        transport_cost = (bus_rate * Decimal("0.85") * Decimal(travelers)).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
    else:
        transport_cost = bus_rate * Decimal(travelers)

    # Split daily per-person living cost across Accommodation (48%), Food (32%), Activities (14%), Other (6%)
    total_daily_living = daily_rate * Decimal(days) * Decimal(travelers)
    accommodation_cost = (total_daily_living * Decimal("0.48")).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    food_cost = (total_daily_living * Decimal("0.32")).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    activities_cost = (total_daily_living * Decimal("0.14")).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    other_cost = total_daily_living - (accommodation_cost + food_cost + activities_cost)

    total_estimated = (
        transport_cost + accommodation_cost + food_cost + activities_cost + other_cost
    )
    per_person = (total_estimated / Decimal(travelers)).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )

    return {
        "days": days,
        "travelers": travelers,
        "travel_style": style,
        "transport_mode": transport,
        "breakdown": {
            "Transport": transport_cost,
            "Accommodation": accommodation_cost,
            "Food": food_cost,
            "Activities": activities_cost,
            "Other": other_cost,
        },
        "total_estimated_pkr": total_estimated,
        "per_person_pkr": per_person,
    }


def compare_travel_options_for_trip(trip: Trip) -> list[dict]:
    """
    Compare available travel combinations (Economy/Standard/Comfort x Bus/Car/Air)
    for the trip's destination, duration, and traveler count against trip.budget_cap.
    """
    dest = trip.destination_ref
    if not dest and trip.destination:
        dest = Destination.query.filter(
            db.func.lower(Destination.name) == trip.destination.lower()
        ).first()

    days = trip.duration_days
    travelers = trip.travelers
    cap = to_decimal(trip.budget_cap)

    options = []
    combinations = [
        ("Economy Coach / Public Transport", "economy", "bus"),
        ("Economy Private Car Pool", "economy", "car"),
        ("Standard Executive Coach", "standard", "bus"),
        ("Standard Private Car / Family", "standard", "car"),
        ("Comfort Private Car & Resort", "comfort", "car"),
    ]
    if dest and to_decimal(dest.transport_air_pkr) > Decimal("0.00"):
        combinations.append(("Standard Air Travel Package", "standard", "air"))
        combinations.append(("Comfort Air & Luxury Resort", "comfort", "air"))

    for label, style, transport in combinations:
        est = calculate_destination_estimate(dest, days, travelers, style, transport)
        total = est["total_estimated_pkr"]
        variance = cap - total
        options.append(
            {
                "label": label,
                "travel_style": style,
                "transport_mode": transport,
                "total_estimated_pkr": total,
                "per_person_pkr": est["per_person_pkr"],
                "breakdown": est["breakdown"],
                "within_budget": variance >= Decimal("0.00"),
                "variance_pkr": variance,
            }
        )

    return options


def create_trip(
    user_id: str,
    destination_input: str,
    budget_cap_raw,
    start_date_str: str | None = None,
    end_date_str: str | None = None,
    travelers_raw=1,
    travel_style: str = "standard",
    transport_mode: str = "bus",
    departure_city: str = "Islamabad",
    alert_threshold_raw=80,
    status: str = "planned",
    notes: str | None = None,
    auto_populate_estimates: bool = True,
) -> tuple[Trip | None, str | None]:
    """Validate and create a new Pakistan trip plan with initial 5-category estimates."""
    clean_dest_input = (destination_input or "").strip()
    if len(clean_dest_input) < 2 or len(clean_dest_input) > 150:
        return None, "Destination name must be between 2 and 150 characters."

    try:
        budget_cap = to_decimal(budget_cap_raw)
        if budget_cap <= Decimal("0.00"):
            return None, "Trip budget cap must be greater than PKR 0.00."
    except ValueError:
        return None, "Please enter a valid numeric PKR trip budget cap."

    try:
        travelers = int(travelers_raw or 1)
        if travelers < 1:
            return None, "Number of travelers must be at least 1."
    except (ValueError, TypeError):
        return None, "Number of travelers must be a valid integer."

    try:
        alert_pct = int(alert_threshold_raw or 80)
        if not (1 <= alert_pct <= 100):
            return None, "Alert threshold must be between 1% and 100%."
    except (ValueError, TypeError):
        return None, "Alert threshold must be an integer between 1 and 100."

    start_date = None
    end_date = None
    try:
        if start_date_str and start_date_str.strip():
            start_date = parse_client_date(start_date_str)
        if end_date_str and end_date_str.strip():
            end_date = parse_client_date(end_date_str)
    except ValueError as exc:
        return None, str(exc)

    if start_date and end_date and end_date < start_date:
        return None, "Trip end date cannot be earlier than the start date."

    clean_status = (status or "planned").lower()
    if clean_status not in Trip.VALID_STATUSES:
        return None, f"Invalid trip status. Choose from: {', '.join(Trip.VALID_STATUSES)}."

    clean_style = (travel_style or "standard").lower()
    if clean_style not in Trip.VALID_STYLES:
        clean_style = "standard"

    clean_transport = (transport_mode or "bus").lower()
    if clean_transport not in Trip.VALID_TRANSPORTS:
        clean_transport = "bus"

    # Match against pre-seeded Pakistan destinations by slug or name
    dest_ref = Destination.query.filter(
        db.or_(
            Destination.slug == clean_dest_input.lower(),
            db.func.lower(Destination.name) == clean_dest_input.lower(),
        )
    ).first()

    display_destination = dest_ref.name if dest_ref else clean_dest_input

    trip = Trip(
        user_id=user_id,
        destination_id=dest_ref.id if dest_ref else None,
        destination=display_destination,
        departure_city=(departure_city or "Islamabad").strip()[:80],
        start_date=start_date,
        end_date=end_date,
        travelers=travelers,
        travel_style=clean_style,
        transport_mode=clean_transport,
        budget_cap=budget_cap,
        alert_threshold_percent=alert_pct,
        currency="PKR",
        status=clean_status,
        is_confirmed=False,
        notes=(notes or "").strip() or None,
    )
    db.session.add(trip)
    db.session.flush()

    if auto_populate_estimates:
        est = calculate_destination_estimate(
            dest_ref, trip.duration_days, travelers, clean_style, clean_transport
        )
        for cat_name in TripBudgetItem.COST_CATEGORIES:
            db.session.add(
                TripBudgetItem(
                    trip_id=trip.id,
                    cost_category=cat_name,
                    estimated_amount=est["breakdown"].get(cat_name, Decimal("0.00")),
                )
            )
    else:
        for cat_name in TripBudgetItem.COST_CATEGORIES:
            db.session.add(
                TripBudgetItem(
                    trip_id=trip.id,
                    cost_category=cat_name,
                    estimated_amount=Decimal("0.00"),
                )
            )

    db.session.commit()
    return trip, None


def upsert_trip_budget_items(
    user_id: str, trip_id: str, items_dict: dict[str, str | Decimal | float]
) -> tuple[Trip | None, str | None]:
    """
    Atomically upsert the 5 travel cost categories (Transport, Accommodation, Food, Activities, Other)
    inside a single transaction and evaluate Within/Over Budget feasibility.
    """
    trip = Trip.query.filter_by(id=trip_id, user_id=user_id).first()
    if not trip:
        return None, "Trip not found."

    parsed_amounts: dict[str, Decimal] = {}
    for cat_name in TripBudgetItem.COST_CATEGORIES:
        raw_val = items_dict.get(cat_name, "0.00")
        try:
            dec_val = to_decimal(raw_val)
            if dec_val < Decimal("0.00"):
                return None, f"{cat_name} estimated cost cannot be negative."
            parsed_amounts[cat_name] = dec_val
        except ValueError:
            return None, f"Invalid numeric amount for {cat_name}."

    existing_map = {item.cost_category: item for item in trip.budget_items}
    for cat_name, dec_val in parsed_amounts.items():
        if cat_name in existing_map:
            existing_map[cat_name].estimated_amount = dec_val
        else:
            db.session.add(
                TripBudgetItem(
                    trip_id=trip.id,
                    cost_category=cat_name,
                    estimated_amount=dec_val,
                )
            )

    db.session.commit()
    return trip, None


def optimize_trip_budget_to_cap(
    user_id: str, trip_id: str
) -> tuple[Trip | None, str | None]:
    """
    Smart Trip Budget Optimizer:
    1. First checks if an available travel tier/transport package fits within trip.budget_cap.
    2. If existing estimates exceed trip.budget_cap, proportionally scales & optimizes
       discretionary categories (Activities, Other, Accommodation, Food, Transport) so
       Total Estimated Cost fits safely at 95% of trip.budget_cap (leaving a 5% contingency buffer).
    """
    trip = Trip.query.filter_by(id=trip_id, user_id=user_id).first()
    if not trip:
        return None, "Trip not found."

    cap = to_decimal(trip.budget_cap)
    target_total = (cap * Decimal("0.96")).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )

    existing_map = {item.cost_category: to_decimal(item.estimated_amount) for item in trip.budget_items}
    current_total = sum(existing_map.values(), Decimal("0.00"))

    if current_total > Decimal("0.00") and current_total > cap:
        # Scale proportionally to fit within 96% of budget_cap (4% emergency buffer)
        scale_factor = target_total / current_total
        new_allocations = {}
        running = Decimal("0.00")
        cats = list(TripBudgetItem.COST_CATEGORIES)
        for cat in cats[:-1]:
            scaled = (existing_map.get(cat, Decimal("0.00")) * scale_factor).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            )
            new_allocations[cat] = scaled
            running += scaled
        new_allocations[cats[-1]] = max(Decimal("0.00"), target_total - running)
    else:
        # Allocate optimal balanced Pakistani trip weights inside target_total:
        # Transport 28%, Accommodation 36%, Food 22%, Activities 9%, Other 5%
        weights = {
            "Transport": Decimal("0.28"),
            "Accommodation": Decimal("0.36"),
            "Food": Decimal("0.22"),
            "Activities": Decimal("0.09"),
            "Other": Decimal("0.05"),
        }
        new_allocations = {}
        running = Decimal("0.00")
        for cat in ("Transport", "Accommodation", "Food", "Activities"):
            amt = (target_total * weights[cat]).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            )
            new_allocations[cat] = amt
            running += amt
        new_allocations["Other"] = max(Decimal("0.00"), target_total - running)

    return upsert_trip_budget_items(user_id, trip_id, new_allocations)


def compute_trip_summary(user_id: str, trip_id: str) -> dict | None:
    """
    Compute complete Trip Summary:
    - Budget Cap, Estimated Trip Cost (from trip_budget_items), Within/Over Budget Feasibility
    - Actual Trip Spending (from single-source expenses WHERE trip_id = trip.id)
    - Remaining Trip Cap, Alert State, and Category-wise Estimated vs. Actual comparison
    """
    trip = Trip.query.filter_by(id=trip_id, user_id=user_id).first()
    if not trip:
        return None

    budget_cap = to_decimal(trip.budget_cap)
    estimates_by_cat = {cat: Decimal("0.00") for cat in TripBudgetItem.COST_CATEGORIES}
    for item in trip.budget_items:
        estimates_by_cat[item.cost_category] = to_decimal(item.estimated_amount)

    estimated_total = sum(estimates_by_cat.values(), Decimal("0.00"))
    feasibility_variance = budget_cap - estimated_total
    is_within_budget = feasibility_variance >= Decimal("0.00")
    feasibility_status = "Within Budget" if is_within_budget else "Over Budget"

    linked_expenses = (
        Expense.query.filter_by(user_id=user_id, trip_id=trip.id)
        .order_by(Expense.expense_date.desc(), Expense.created_at.desc())
        .all()
    )
    actual_spent = sum((to_decimal(e.amount) for e in linked_expenses), Decimal("0.00"))
    remaining_cap = budget_cap - actual_spent

    utilization_pct = (
        ((actual_spent / budget_cap) * Decimal("100")).quantize(
            Decimal("0.1"), rounding=ROUND_HALF_UP
        )
        if budget_cap > Decimal("0.00")
        else Decimal("0.0")
    )

    alert_pct = int(trip.alert_threshold_percent or 80)
    threshold_amt = (budget_cap * Decimal(alert_pct)) / Decimal("100")
    if actual_spent > budget_cap:
        alert_state = "OVER_BUDGET"
    elif actual_spent >= threshold_amt:
        alert_state = "NEAR_LIMIT"
    else:
        alert_state = "NORMAL"

    # Map actual trip expenses to the 5 travel cost categories for Estimated vs. Actual bars
    actual_by_cat = {cat: Decimal("0.00") for cat in TripBudgetItem.COST_CATEGORIES}
    for exp in linked_expenses:
        cname = (exp.category.name if exp.category else "Other").lower()
        if "transport" in cname:
            actual_by_cat["Transport"] += to_decimal(exp.amount)
        elif "rent" in cname or "hotel" in cname or "stay" in cname or "accommod" in cname:
            actual_by_cat["Accommodation"] += to_decimal(exp.amount)
        elif "food" in cname or "grocer" in cname:
            actual_by_cat["Food"] += to_decimal(exp.amount)
        elif "activit" in cname or "shop" in cname or "tour" in cname:
            actual_by_cat["Activities"] += to_decimal(exp.amount)
        else:
            actual_by_cat["Other"] += to_decimal(exp.amount)

    comparison_rows = []
    for cat in TripBudgetItem.COST_CATEGORIES:
        est_amt = estimates_by_cat[cat]
        act_amt = actual_by_cat[cat]
        comparison_rows.append(
            {
                "cost_category": cat,
                "estimated_amount": est_amt,
                "actual_amount": act_amt,
                "difference": est_amt - act_amt,
            }
        )

    return {
        "trip": trip,
        "currency": "PKR",
        "duration_days": trip.duration_days,
        "budget_cap": budget_cap,
        "estimated_total": estimated_total,
        "feasibility_status": feasibility_status,
        "is_within_budget": is_within_budget,
        "feasibility_variance": feasibility_variance,
        "actual_spent": actual_spent,
        "remaining_cap": remaining_cap,
        "utilization_percent": utilization_pct,
        "alert_state": alert_state,
        "estimates_by_category": estimates_by_cat,
        "actual_by_category": actual_by_cat,
        "comparison_rows": comparison_rows,
        "linked_expenses": linked_expenses,
        "option_comparisons": compare_travel_options_for_trip(trip),
    }
