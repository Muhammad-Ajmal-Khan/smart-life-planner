"""
Pakistan Trip Planner, Destination Explorer, Optimizer, Confirmation & IDOR Defense Tests (tests/test_trips.py)
Verifies Acceptance Criteria #10, #11, #12, and #15.
"""

from app.models.trip import Destination, Trip


def test_public_destination_explorer_and_trip_calculator_api(client, app):
    with app.app_context():
        assert Destination.query.count() >= 12

    dest_page = client.get("/destinations")
    assert dest_page.status_code == 200
    assert b"Hunza Valley" in dest_page.data
    assert b"Skardu" in dest_page.data

    detail_page = client.get("/destinations/hunza-valley?days=5&travelers=2")
    assert detail_page.status_code == 200
    assert b"Compare Travel Options" in detail_page.data

    calc_api = client.get(
        "/api/v1/trip-calculator?destination=hunza-valley&days=5&travelers=2&style=standard&transport=bus"
    )
    assert calc_api.status_code == 200
    data = calc_api.get_json()
    assert data["destination"] == "Hunza Valley"
    assert float(data["total_estimated_pkr"]) > 0
    assert set(data["breakdown"].keys()) == {
        "Transport",
        "Accommodation",
        "Food",
        "Activities",
        "Other",
    }


def test_trip_over_budget_feasibility_optimizer_confirmation_and_idor(client, app):
    # Register User A
    client.post(
        "/auth/register",
        data={"name": "User A", "email": "usera@example.com", "password": "Password123!"},
    )

    # Create a luxury Hunza trip with a tight PKR 50,000 cap so initial Comfort Air estimates exceed cap
    res = client.post(
        "/trips/new",
        data={
            "destination": "Hunza Valley",
            "departure_city": "Islamabad",
            "start_date": "2026-12-01",
            "end_date": "2026-12-05",
            "travelers": "2",
            "travel_style": "comfort",
            "transport_mode": "air",
            "budget_cap": "50000.00",
            "alert_threshold_percent": "80",
            "auto_populate_estimates": "1",
        },
    )
    assert res.status_code == 302

    with app.app_context():
        trip = Trip.query.first()
        trip_id = trip.id

    # Check initial feasibility is Over Budget
    before_opt = client.get(f"/api/v1/trips/{trip_id}/summary").get_json()
    assert before_opt["is_within_budget"] is False
    assert before_opt["feasibility_status"] == "Over Budget"

    # Run 1-Click Auto-Optimizer -> fits estimates safely within PKR 50,000 cap
    opt_res = client.post(f"/trips/{trip_id}/optimize", follow_redirects=True)
    assert opt_res.status_code == 200

    after_opt = client.get(f"/api/v1/trips/{trip_id}/summary").get_json()
    assert after_opt["is_within_budget"] is True
    assert after_opt["feasibility_status"] == "Within Budget"
    assert float(after_opt["estimated_total"]) <= 50000.00

    # Confirm trip & update status to ongoing
    conf_res = client.post(
        f"/trips/{trip_id}/confirm",
        data={"status": "ongoing"},
        follow_redirects=True,
    )
    assert conf_res.status_code == 200
    after_conf = client.get(f"/api/v1/trips/{trip_id}/summary").get_json()
    assert after_conf["is_confirmed"] is True
    assert after_conf["status"] == "ongoing"

    # Cross-User IDOR Defense: User B must get 404 when probing User A's trip
    client.post("/auth/logout")
    client.post(
        "/auth/register",
        data={"name": "User B", "email": "userb@example.com", "password": "Password123!"},
    )
    assert client.get(f"/trips/{trip_id}").status_code == 404
    assert client.get(f"/api/v1/trips/{trip_id}/summary").status_code == 404
    assert client.post(f"/trips/{trip_id}/delete").status_code == 404
