"""
ReportLab PDF Report Generation Tests (tests/test_pdf.py)
Verifies downloadable PDF generation for both Module A (Pakistan Trip Report PDF)
and Module B (Monthly Financial Budget Statement PDF).
"""

from app.models.budget import Category
from app.models.trip import Trip


def test_monthly_budget_and_trip_pdf_generation(client, app):
    client.post(
        "/auth/register",
        data={
            "name": "Zainab Malik",
            "email": "zainab@example.com",
            "password": "Password123!",
            "role": "Business",
        },
    )

    with app.app_context():
        cat = Category.query.filter_by(name="Food", is_default=True).first()
        cat_id = cat.id

    client.post(
        "/budget",
        data={
            "year": "2026",
            "month": "11",
            "budget_amount": "120000.00",
            "income_amount": "180000.00",
            "alert_threshold_percent": "80",
        },
    )
    client.post(
        "/expenses/new",
        data={
            "amount": "15000.00",
            "category_id": cat_id,
            "expense_date": "2026-11-12",
            "note": "Business dinner & groceries",
        },
    )

    # 1. Verify Monthly Budget Report PDF download
    monthly_pdf = client.get("/reports/monthly/2026/11/pdf")
    assert monthly_pdf.status_code == 200
    assert monthly_pdf.mimetype == "application/pdf"
    assert monthly_pdf.data.startswith(b"%PDF-1.")
    assert len(monthly_pdf.data) > 1500

    # 2. Create a Pakistan trip and verify Trip Report PDF download
    client.post(
        "/trips/new",
        data={
            "destination": "Skardu & Deosai Plains",
            "departure_city": "Islamabad",
            "start_date": "2026-11-20",
            "end_date": "2026-11-25",
            "travelers": "3",
            "travel_style": "standard",
            "transport_mode": "air",
            "budget_cap": "250000.00",
            "alert_threshold_percent": "80",
        },
    )

    with app.app_context():
        trip = Trip.query.first()
        trip_id = trip.id

    trip_pdf = client.get(f"/trips/{trip_id}/report.pdf")
    assert trip_pdf.status_code == 200
    assert trip_pdf.mimetype == "application/pdf"
    assert trip_pdf.data.startswith(b"%PDF-1.")
    assert len(trip_pdf.data) > 1500
