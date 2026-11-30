"""
Monthly Budget Manager, Categories, Expenses, Alert State Machine & Worked PKR Example Tests (tests/test_budget.py)
Verifies Acceptance Criteria #04, #05, #06, #07, #08, #09, and #13 (Worked PKR Verification Example from Blueprint Page 10).
"""

from decimal import Decimal
from app.models.budget import Category
from app.services.budget_service import compute_monthly_summary


def _register_and_login(client, email="budget_user@example.com", name="Bilal Ahmed"):
    client.post(
        "/auth/register",
        data={"name": name, "email": email, "password": "Password123!"},
    )


def test_nine_starter_categories_and_custom_category_isolation(client, app):
    _register_and_login(client, "user1@example.com", "User One")

    with app.app_context():
        defaults = Category.query.filter(Category.user_id.is_(None)).all()
        assert len(defaults) == 9
        default_names = {c.name for c in defaults}
        assert {
            "Food",
            "Groceries",
            "Home Rent",
            "Bills",
            "Medical",
            "Transport",
            "Education",
            "Shopping",
            "Other",
        } == default_names

    # Create private custom category for User 1
    res = client.post("/api/v1/categories", json={"name": "Hostel Rent"})
    assert res.status_code == 201
    custom_cat_id = res.get_json()["id"]

    # Duplicate custom category returns 409
    dup = client.post("/api/v1/categories", json={"name": "hostel rent"})
    assert dup.status_code == 409

    # User 2 cannot see or use User 1's private custom category
    client.post("/auth/logout")
    _register_and_login(client, "user2@example.com", "User Two")
    cats_u2 = client.get("/api/v1/categories").get_json()["categories"]
    u2_names = {c["name"] for c in cats_u2}
    assert "Hostel Rent" not in u2_names

    # User 2 attempting to log an expense with User 1's custom category fails
    bad_exp = client.post(
        "/expenses/new",
        data={
            "amount": "1500.00",
            "category_id": custom_cat_id,
            "expense_date": "2026-11-15",
            "note": "Unauthorized category test",
        },
    )
    assert bad_exp.status_code == 400


def test_graceful_no_budget_and_month_boundary_isolation(client, app):
    _register_and_login(client, "nobudget@example.com")

    with app.app_context():
        food_cat = Category.query.filter_by(name="Food", is_default=True).first()
        food_id = food_cat.id

    # Log expenses on Oct 31, Nov 01, and leap-year Feb 29 (2024) BEFORE setting any budget
    for dt_str, amt in [
        ("2026-10-31", "1200.50"),
        ("2026-11-01", "3400.75"),
        ("2024-02-29", "999.25"),
    ]:
        resp = client.post(
            "/expenses/new",
            data={
                "amount": amt,
                "category_id": food_id,
                "expense_date": dt_str,
                "note": f"Entry on {dt_str}",
            },
        )
        assert resp.status_code == 302

    # Verify Oct 2026, Nov 2026, and Feb 2024 are strictly isolated and in NO_BUDGET state
    oct_json = client.get("/api/v1/dashboard/summary?year=2026&month=10").get_json()
    assert oct_json["alert_state"] == "NO_BUDGET"
    assert oct_json["total_spent"] == "1200.50"

    nov_json = client.get("/api/v1/dashboard/summary?year=2026&month=11").get_json()
    assert nov_json["alert_state"] == "NO_BUDGET"
    assert nov_json["total_spent"] == "3400.75"

    feb_json = client.get("/api/v1/dashboard/summary?year=2024&month=2").get_json()
    assert feb_json["total_spent"] == "999.25"


def test_worked_pkr_verification_example_and_zero_double_counting(client, app):
    """
    Exact verification of the Worked PKR Verification Example from Blueprint Page 10:
    - Monthly Budget = PKR 100,000 (Income = PKR 140,000; Alert = 80%)
    - Routine daily expenses = PKR 55,000
    - Planned Swat Trip cap = PKR 35,000; 5-category estimates sum to PKR 34,000
      -> Within Budget (+PKR 1,000 buffer)
    - Actual trip-linked expenses = PKR 31,000 (Remaining Trip Budget = PKR 4,000)
    - Monthly Dashboard sums 55,000 + 31,000 = PKR 86,000 (counted once; 86.0% utilization
      -> NEAR_LIMIT Amber Warning; Remaining Budget = PKR 14,000; Net Savings = PKR 54,000)
    """
    _register_and_login(client, "worked_example@example.com")

    with app.app_context():
        groceries_cat = Category.query.filter_by(name="Groceries", is_default=True).first()
        transport_cat = Category.query.filter_by(name="Transport", is_default=True).first()
        groceries_id = groceries_cat.id
        transport_id = transport_cat.id

    # 1. Set Monthly Budget for Nov 2026: Budget 100,000, Income 140,000, Alert 80%
    b_res = client.post(
        "/budget",
        data={
            "year": "2026",
            "month": "11",
            "budget_amount": "100000.00",
            "income_amount": "140000.00",
            "alert_threshold_percent": "80",
        },
    )
    assert b_res.status_code == 302

    # 2. Log routine daily expenses = PKR 55,000
    client.post(
        "/expenses/new",
        data={
            "amount": "55000.00",
            "category_id": groceries_id,
            "expense_date": "2026-11-10",
            "note": "Monthly household routine expenses",
        },
    )

    # 3. Create Planned Swat Trip with cap = PKR 35,000
    client.post(
        "/trips/new",
        data={
            "destination": "Swat, Malam Jabba & Kalam Valley",
            "departure_city": "Islamabad",
            "start_date": "2026-11-15",
            "end_date": "2026-11-18",
            "travelers": "2",
            "travel_style": "standard",
            "transport_mode": "bus",
            "budget_cap": "35000.00",
            "alert_threshold_percent": "80",
        },
    )

    from app.models.trip import Trip

    with app.app_context():
        swat_trip = Trip.query.first()
        swat_trip_id = swat_trip.id

    # 4. Set 5-category pre-trip estimates summing to PKR 34,000
    client.post(
        f"/trips/{swat_trip_id}/estimate",
        data={
            "est_Transport": "8000.00",
            "est_Accommodation": "12000.00",
            "est_Food": "8000.00",
            "est_Activities": "4000.00",
            "est_Other": "2000.00",
        },
    )

    # Verify pre-trip estimates NEVER hit monthly spending (still PKR 55,000)
    mid_summary = client.get("/api/v1/dashboard/summary?year=2026&month=11").get_json()
    assert mid_summary["total_spent"] == "55000.00"
    assert mid_summary["alert_state"] == "NORMAL"

    # 5. Log actual trip-linked expense = PKR 31,000
    client.post(
        "/expenses/new",
        data={
            "amount": "31000.00",
            "category_id": transport_id,
            "trip_id": swat_trip_id,
            "expense_date": "2026-11-16",
            "note": "Swat trip actual spending",
        },
    )

    # 6. Verify Trip Summary
    trip_json = client.get(f"/api/v1/trips/{swat_trip_id}/summary").get_json()
    assert trip_json["budget_cap"] == "35000.00"
    assert trip_json["estimated_total"] == "34000.00"
    assert trip_json["is_within_budget"] is True
    assert trip_json["feasibility_variance"] == "1000.00"
    assert trip_json["actual_spent"] == "31000.00"
    assert trip_json["remaining_cap"] == "4000.00"

    # 7. Verify Monthly Dashboard Summary (55,000 + 31,000 = 86,000 counted once!)
    final_summary = client.get("/api/v1/dashboard/summary?year=2026&month=11").get_json()
    assert final_summary["total_spent"] == "86000.00"
    assert final_summary["routine_spent"] == "55000.00"
    assert final_summary["trip_linked_spent"] == "31000.00"
    assert final_summary["utilization_percent"] == "86.0"
    assert final_summary["alert_state"] == "NEAR_LIMIT"
    assert final_summary["remaining_budget"] == "14000.00"
    assert final_summary["net_savings"] == "54000.00"

    # 8. Test OVER_BUDGET transition and transition back down on delete
    client.post(
        "/expenses/new",
        data={
            "amount": "20000.00",
            "category_id": groceries_id,
            "expense_date": "2026-11-20",
            "note": "Extra purchase pushing over 100k",
        },
    )
    over_summary = client.get("/api/v1/dashboard/summary?year=2026&month=11").get_json()
    assert over_summary["total_spent"] == "106000.00"
    assert over_summary["alert_state"] == "OVER_BUDGET"

    # Delete the 20,000 expense -> transitions immediately back to NEAR_LIMIT (86,000)
    from app.models.budget import Expense

    with app.app_context():
        extra_exp = Expense.query.filter_by(note="Extra purchase pushing over 100k").first()
        extra_id = extra_exp.id

    client.post(f"/expenses/{extra_id}/delete")
    back_summary = client.get("/api/v1/dashboard/summary?year=2026&month=11").get_json()
    assert back_summary["total_spent"] == "86000.00"
    assert back_summary["alert_state"] == "NEAR_LIMIT"

    # 9. Deleting the Swat trip sets expenses.trip_id = NULL and preserves the 86,000 monthly total
    client.post(f"/trips/{swat_trip_id}/delete")
    after_trip_del = client.get("/api/v1/dashboard/summary?year=2026&month=11").get_json()
    assert after_trip_del["total_spent"] == "86000.00"


def test_income_records_category_limits_expense_edit_and_all_views(client, app):
    _register_and_login(client, "full_views@example.com", "Hina Raza")

    with app.app_context():
        food_cat = Category.query.filter_by(name="Food", is_default=True).first()
        food_id = food_cat.id

    # Add itemized income source
    inc_res = client.post(
        "/budget/income/add",
        data={
            "source_name": "Freelance Consulting",
            "amount": "45000.00",
            "received_date": "2026-11-05",
        },
        follow_redirects=True,
    )
    assert inc_res.status_code == 200
    assert b"Freelance Consulting" in inc_res.data

    # Set per-category monthly limit for Food (PKR 10,000)
    lim_res = client.post(
        "/categories/limits",
        data={
            "year": "2026",
            "month": "11",
            "category_id": food_id,
            "limit_amount": "10000.00",
        },
        follow_redirects=True,
    )
    assert lim_res.status_code == 200
    assert b"10,000.00" in lim_res.data

    # Log Food expense of PKR 12,500 (exceeding category limit of 10,000)
    client.post(
        "/expenses/new",
        data={
            "amount": "12500.00",
            "category_id": food_id,
            "expense_date": "2026-11-12",
            "note": "Family dinner gathering",
        },
    )

    from app.models.budget import Expense

    with app.app_context():
        exp = Expense.query.first()
        exp_id = exp.id

    # Edit expense down to PKR 8,500 (now within category limit)
    edit_res = client.post(
        f"/expenses/{exp_id}/edit",
        data={
            "amount": "8500.00",
            "category_id": food_id,
            "expense_date": "2026-11-12",
            "note": "Updated dinner gathering cost",
        },
        follow_redirects=True,
    )
    assert edit_res.status_code == 200
    assert b"8,500.00" in edit_res.data

    # Verify all major UI views render with HTTP 200
    for path in [
        "/",
        "/about",
        "/destinations",
        "/destinations/skardu-deosai",
        "/dashboard?year=2026&month=11",
        "/budget?year=2026&month=11",
        "/categories?year=2026&month=11",
        "/expenses?year=2026&month=11",
        "/expenses/new",
        f"/expenses/{exp_id}/edit",
        "/reports?year=2026&month=11",
        "/trips",
        "/trips/new",
        "/profile",
    ]:
        view_res = client.get(path)
        assert view_res.status_code == 200, f"Expected 200 on {path}, got {view_res.status_code}"

    # Verify 404 handler on unknown route
    not_found = client.get("/non-existent-route-12345")
    assert not_found.status_code == 404
    assert b"404" in not_found.data

