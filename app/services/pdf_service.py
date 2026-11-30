"""
ReportLab PDF Report Generation Service (app/services/pdf_service.py)
Generates downloadable, publication-grade PDF documents for:
1. Module A: Pakistan Trip Itinerary, Cost Estimates & Actual Budget Report PDF
2. Module B: Monthly Personal Financial Budget & Expense Statement PDF
"""

from datetime import datetime
from io import BytesIO
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)
from app.extensions import format_pkr

BRAND_GREEN = colors.HexColor("#14532D")
BRAND_LIGHT = colors.HexColor("#F0FDF4")
SLATE_DARK = colors.HexColor("#0F172A")
SLATE_MUTED = colors.HexColor("#475569")
BORDER_GRAY = colors.HexColor("#CBD5E1")
AMBER_BG = colors.HexColor("#FEF3C7")
RED_BG = colors.HexColor("#FEE2E2")


def _build_styles():
    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            name="ReportBannerTitle",
            fontName="Helvetica-Bold",
            fontSize=18,
            leading=22,
            textColor=BRAND_GREEN,
            spaceAfter=4,
        )
    )
    styles.add(
        ParagraphStyle(
            name="ReportSubtitle",
            fontName="Helvetica",
            fontSize=10,
            leading=14,
            textColor=SLATE_MUTED,
            spaceAfter=12,
        )
    )
    styles.add(
        ParagraphStyle(
            name="SectionHeading",
            fontName="Helvetica-Bold",
            fontSize=12,
            leading=16,
            textColor=BRAND_GREEN,
            spaceBefore=12,
            spaceAfter=6,
        )
    )
    styles.add(
        ParagraphStyle(
            name="BodyCompact",
            fontName="Helvetica",
            fontSize=9.5,
            leading=13,
            textColor=SLATE_DARK,
        )
    )
    return styles


def generate_monthly_budget_pdf(user, summary: dict) -> bytes:
    """Generate a complete Monthly Budget & Expense Report PDF using ReportLab."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
        title=f"Smart Life Planner - Monthly Budget Report ({summary['month_name']} {summary['year']})",
    )
    styles = _build_styles()
    elements = []

    # Header
    elements.append(
        Paragraph(
            f"SMART LIFE PLANNER — Monthly Financial Report ({summary['month_name']} {summary['year']})",
            styles["ReportBannerTitle"],
        )
    )
    generated_ts = datetime.now().strftime("%Y-%m-%d %H:%M PKT")
    profile_meta = f"Account Holder: {user.name} ({user.email})"
    if user.role:
        profile_meta += f" | Profile: {user.role}"
    elements.append(
        Paragraph(
            f"{profile_meta} | Generated: {generated_ts} | Currency: PKR",
            styles["ReportSubtitle"],
        )
    )

    # KPI Summary Table
    elements.append(Paragraph("1. Monthly Financial Overview & Alert Status", styles["SectionHeading"]))

    budget_str = format_pkr(summary["budget_amount"]) if summary["has_budget"] else "Not Set (NO_BUDGET)"
    income_str = format_pkr(summary["total_income"]) if summary["has_income"] else "Not Entered"
    remaining_str = format_pkr(summary["remaining_budget"]) if summary["has_budget"] else "N/A"
    savings_str = format_pkr(summary["net_savings"]) if summary["net_savings"] is not None else "N/A"

    kpi_data = [
        ["Metric", "Value (PKR)", "Metric", "Value (PKR)"],
        ["Monthly Budget Limit", budget_str, "Total Monthly Income", income_str],
        [
            "Total Monthly Spending",
            format_pkr(summary["total_spent"]),
            "Remaining Monthly Budget",
            remaining_str,
        ],
        [
            "Routine Household Spend",
            format_pkr(summary["routine_spent"]),
            "Trip-Linked Spend (Single-Count)",
            format_pkr(summary["trip_linked_spent"]),
        ],
        [
            "Budget Utilization %",
            f"{summary['utilization_percent']}% (Alert @ {summary['alert_threshold_percent']}%)",
            "Net Monthly Savings",
            savings_str,
        ],
        ["Alert State", summary["alert_state"], "Total Transactions", str(summary["transaction_count"])],
    ]

    kpi_table = Table(kpi_data, colWidths=[42 * mm, 47 * mm, 45 * mm, 44 * mm])
    kpi_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), BRAND_GREEN),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("BACKGROUND", (0, 1), (-1, -1), colors.white),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, BRAND_LIGHT]),
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER_GRAY),
                ("PADDING", (0, 0), (-1, -1), 6),
                ("FONTNAME", (0, 1), (0, -1), "Helvetica-Bold"),
                ("FONTNAME", (2, 1), (2, -1), "Helvetica-Bold"),
            ]
        )
    )
    elements.append(kpi_table)
    elements.append(Spacer(1, 6))
    elements.append(Paragraph(f"<b>Status Summary:</b> {summary['alert_message']}", styles["BodyCompact"]))

    # Category Breakdown Table
    elements.append(Paragraph("2. Category-Wise Planned vs. Actual Breakdown", styles["SectionHeading"]))
    cat_rows = [["Category", "Transactions", "Planned Limit", "Actual Spent", "Share %", "Status"]]
    if summary["category_breakdown"]:
        for cb in summary["category_breakdown"]:
            limit_txt = format_pkr(cb["planned_limit"]) if cb["planned_limit"] is not None else "—"
            status_txt = "OVER LIMIT" if cb["is_over_category_limit"] else "Within Limit"
            cat_rows.append(
                [
                    cb["category_name"],
                    str(cb["count"]),
                    limit_txt,
                    format_pkr(cb["amount"]),
                    f"{cb['share_percent']}%",
                    status_txt,
                ]
            )
    else:
        cat_rows.append(["No expenses logged for this month", "0", "—", "PKR 0.00", "0.0%", "—"])

    cat_table = Table(cat_rows, colWidths=[44 * mm, 24 * mm, 32 * mm, 34 * mm, 20 * mm, 24 * mm])
    cat_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), BRAND_GREEN),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, BRAND_LIGHT]),
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER_GRAY),
                ("PADDING", (0, 0), (-1, -1), 5),
                ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
                ("ALIGN", (0, 0), (0, -1), "LEFT"),
            ]
        )
    )
    elements.append(cat_table)

    # Financial Insights
    if summary.get("insights"):
        elements.append(Paragraph("3. Smart Financial Insights", styles["SectionHeading"]))
        for insight in summary["insights"]:
            elements.append(Paragraph(f"• {insight}", styles["BodyCompact"]))

    # Itemized Expense Ledger
    elements.append(Paragraph("4. Itemized Monthly Expense Ledger", styles["SectionHeading"]))
    exp_rows = [["Date", "Category", "Linked Trip", "Note", "Amount (PKR)"]]
    if summary["all_expenses"]:
        for exp in summary["all_expenses"]:
            exp_rows.append(
                [
                    exp.expense_date.isoformat() if exp.expense_date else "",
                    exp.category.name if exp.category else "Other",
                    exp.trip.destination if exp.trip else "—",
                    (exp.note or "—")[:45],
                    format_pkr(exp.amount),
                ]
            )
    else:
        exp_rows.append(["—", "—", "—", "No expenses recorded in this period", "PKR 0.00"])

    exp_table = Table(exp_rows, colWidths=[25 * mm, 32 * mm, 35 * mm, 52 * mm, 34 * mm])
    exp_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), BRAND_GREEN),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, BRAND_LIGHT]),
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER_GRAY),
                ("PADDING", (0, 0), (-1, -1), 5),
                ("ALIGN", (4, 1), (4, -1), "RIGHT"),
            ]
        )
    )
    elements.append(exp_table)

    doc.build(elements)
    return buffer.getvalue()


def generate_trip_report_pdf(user, trip_summary: dict) -> bytes:
    """Generate a downloadable Pakistan Trip Planner & Budget Report PDF using ReportLab."""
    trip = trip_summary["trip"]
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
        title=f"Smart Life Planner - Pakistan Trip Report ({trip.destination})",
    )
    styles = _build_styles()
    elements = []

    elements.append(
        Paragraph(
            f"SMART LIFE PLANNER — Pakistan Trip Report: {trip.destination}",
            styles["ReportBannerTitle"],
        )
    )
    generated_ts = datetime.now().strftime("%Y-%m-%d %H:%M PKT")
    elements.append(
        Paragraph(
            f"Traveler: {user.name} ({user.email}) | Generated: {generated_ts} | Currency: PKR",
            styles["ReportSubtitle"],
        )
    )

    # Trip Overview & Feasibility Table
    elements.append(Paragraph("1. Trip Overview & Feasibility Summary", styles["SectionHeading"]))
    dates_str = (
        f"{trip.start_date.isoformat()} to {trip.end_date.isoformat()} ({trip_summary['duration_days']} days)"
        if (trip.start_date and trip.end_date)
        else f"{trip_summary['duration_days']} Days (Flexible Dates)"
    )
    confirm_str = "Confirmed Plan" if trip.is_confirmed else "Draft Plan"

    overview_data = [
        ["Destination", trip.destination, "Departure City", trip.departure_city],
        ["Travel Dates", dates_str, "Travelers", f"{trip.travelers} Person(s)"],
        [
            "Travel Style / Tier",
            trip.travel_style.title(),
            "Transport Mode",
            trip.transport_mode.upper(),
        ],
        ["Trip Status", f"{trip.status.upper()} ({confirm_str})", "Feasibility Check", trip_summary["feasibility_status"]],
        [
            "Trip Budget Cap",
            format_pkr(trip_summary["budget_cap"]),
            "Total Estimated Cost",
            format_pkr(trip_summary["estimated_total"]),
        ],
        [
            "Actual Trip Spent",
            format_pkr(trip_summary["actual_spent"]),
            "Remaining Trip Cap",
            format_pkr(trip_summary["remaining_cap"]),
        ],
    ]

    overview_table = Table(overview_data, colWidths=[38 * mm, 51 * mm, 40 * mm, 49 * mm])
    overview_table.setStyle(
        TableStyle(
            [
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER_GRAY),
                ("ROWBACKGROUNDS", (0, 0), (-1, -1), [BRAND_LIGHT, colors.white]),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    elements.append(overview_table)

    # 5-Category Estimated vs. Actual Table
    elements.append(
        Paragraph("2. Five-Category Travel Cost Estimates vs. Actual Spending", styles["SectionHeading"])
    )
    cat_rows = [["Travel Cost Category", "Pre-Trip Estimate (PKR)", "Actual Logged Spend (PKR)", "Variance (PKR)"]]
    for row in trip_summary["comparison_rows"]:
        cat_rows.append(
            [
                row["cost_category"],
                format_pkr(row["estimated_amount"]),
                format_pkr(row["actual_amount"]),
                format_pkr(row["difference"]),
            ]
        )
    cat_rows.append(
        [
            "TOTAL",
            format_pkr(trip_summary["estimated_total"]),
            format_pkr(trip_summary["actual_spent"]),
            format_pkr(trip_summary["budget_cap"] - trip_summary["actual_spent"]),
        ]
    )

    cat_table = Table(cat_rows, colWidths=[50 * mm, 42 * mm, 44 * mm, 42 * mm])
    cat_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), BRAND_GREEN),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
                ("BACKGROUND", (0, -1), (-1, -1), BRAND_LIGHT),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER_GRAY),
                ("PADDING", (0, 0), (-1, -1), 6),
                ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
            ]
        )
    )
    elements.append(cat_table)

    # Itemized Trip Expenses
    elements.append(
        Paragraph("3. Linked Actual Trip Expenses (Single-Source Ledger)", styles["SectionHeading"])
    )
    exp_rows = [["Date", "Category", "Description / Note", "Amount (PKR)"]]
    if trip_summary["linked_expenses"]:
        for exp in trip_summary["linked_expenses"]:
            exp_rows.append(
                [
                    exp.expense_date.isoformat() if exp.expense_date else "",
                    exp.category.name if exp.category else "Other",
                    (exp.note or "—")[:55],
                    format_pkr(exp.amount),
                ]
            )
    else:
        exp_rows.append(["—", "—", "No actual trip expenses logged yet", "PKR 0.00"])

    exp_table = Table(exp_rows, colWidths=[28 * mm, 38 * mm, 76 * mm, 36 * mm])
    exp_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), BRAND_GREEN),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, BRAND_LIGHT]),
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER_GRAY),
                ("PADDING", (0, 0), (-1, -1), 5),
                ("ALIGN", (3, 1), (3, -1), "RIGHT"),
            ]
        )
    )
    elements.append(exp_table)

    if trip.notes:
        elements.append(Paragraph("4. Trip Itinerary & Notes", styles["SectionHeading"]))
        elements.append(Paragraph(trip.notes, styles["BodyCompact"]))

    doc.build(elements)
    return buffer.getvalue()
