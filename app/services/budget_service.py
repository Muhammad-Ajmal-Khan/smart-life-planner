"""
Monthly Budget, Income, Category & Expense Ledger Service (app/services/budget_service.py)
Implements exact Decimal arithmetic, half-open month date ranges, the 4-state Alert State Machine
(NO_BUDGET, NORMAL, NEAR_LIMIT, OVER_BUDGET), category-wise planned vs. actual comparisons,
strict tenant isolation (IDOR defense), and actionable financial insights.
"""

from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP
from app.extensions import db, to_decimal
from app.models.budget import (
    Budget,
    Category,
    CategoryBudgetLimit,
    Expense,
    IncomeRecord,
)
from app.models.trip import Trip

MONTH_NAMES = [
    "",
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
]


def get_month_window(year: int, month: int) -> tuple[date, date]:
    """
    Compute half-open date range [start_date, next_month_start)
    to prevent 30/31-day and leap-year February boundary bugs.
    """
    start_date = date(year, month, 1)
    if month == 12:
        next_month_start = date(year + 1, 1, 1)
    else:
        next_month_start = date(year, month + 1, 1)
    return start_date, next_month_start


def parse_client_date(date_str: str | None) -> date:
    """Parse YYYY-MM-DD client local date string without UTC day-shift."""
    if not date_str:
        return date.today()
    try:
        return datetime.strptime(date_str.strip(), "%Y-%m-%d").date()
    except ValueError:
        raise ValueError("Invalid date format. Please use YYYY-MM-DD.")


def get_user_categories(user_id: str, include_inactive: bool = False) -> list[Category]:
    """Return all 9 shared default categories plus the user's private custom categories."""
    query = Category.query.filter(
        db.or_(Category.user_id.is_(None), Category.user_id == user_id)
    )
    if not include_inactive:
        query = query.filter(Category.is_active.is_(True))
    return query.order_by(Category.is_default.desc(), Category.name.asc()).all()


def verify_category_access(user_id: str, category_id: str) -> Category | None:
    """IDOR check: ensure category is either a shared default or owned by user_id."""
    cat = db.session.get(Category, category_id)
    if not cat:
        return None
    if cat.user_id is not None and cat.user_id != user_id:
        return None
    return cat


def create_custom_category(
    user_id: str, name: str, icon: str = "tag"
) -> tuple[Category | None, str | None]:
    """Create a private custom category scoped to user_id with case-insensitive uniqueness."""
    clean_name = (name or "").strip()
    if len(clean_name) < 2 or len(clean_name) > 80:
        return None, "Category name must be between 2 and 80 characters."

    duplicate = Category.query.filter(
        db.or_(Category.user_id.is_(None), Category.user_id == user_id),
        db.func.lower(Category.name) == clean_name.lower(),
    ).first()
    if duplicate:
        return None, f"Category '{clean_name}' already exists."

    cat = Category(
        user_id=user_id,
        name=clean_name,
        category_type="expense",
        icon=icon or "tag",
        is_default=False,
        is_active=True,
    )
    db.session.add(cat)
    db.session.commit()
    return cat, None


def upsert_monthly_budget(
    user_id: str,
    year: int,
    month: int,
    budget_amount_raw,
    income_amount_raw=None,
    alert_threshold_raw=80,
) -> tuple[Budget | None, str | None]:
    """Idempotently create or update the monthly PKR budget for (user_id, year, month)."""
    if not (2000 <= year <= 2100) or not (1 <= month <= 12):
        return None, "Year must be between 2000 and 2100 and month between 1 and 12."

    try:
        budget_amount = to_decimal(budget_amount_raw)
    except ValueError:
        return None, "Please enter a valid positive PKR budget amount."

    if budget_amount <= Decimal("0.00"):
        return None, "Monthly budget amount must be greater than PKR 0.00."

    income_amount = None
    if income_amount_raw is not None and str(income_amount_raw).strip() != "":
        try:
            income_amount = to_decimal(income_amount_raw)
            if income_amount < Decimal("0.00"):
                return None, "Monthly income cannot be negative."
        except ValueError:
            return None, "Please enter a valid numeric monthly income."

    try:
        alert_pct = int(alert_threshold_raw or 80)
    except (ValueError, TypeError):
        return None, "Alert threshold must be a whole percentage between 1 and 100."

    if not (1 <= alert_pct <= 100):
        return None, "Alert threshold percentage must be between 1% and 100%."

    budget = Budget.query.filter_by(user_id=user_id, year=year, month=month).first()
    if budget:
        budget.budget_amount = budget_amount
        budget.income_amount = income_amount
        budget.alert_threshold_percent = alert_pct
    else:
        budget = Budget(
            user_id=user_id,
            year=year,
            month=month,
            budget_amount=budget_amount,
            income_amount=income_amount,
            alert_threshold_percent=alert_pct,
            currency="PKR",
        )
        db.session.add(budget)

    db.session.commit()
    return budget, None


def add_income_record(
    user_id: str,
    source_name: str,
    amount_raw,
    received_date_str: str | None = None,
) -> tuple[IncomeRecord | None, str | None]:
    """Add an itemized income source record for a user."""
    clean_source = (source_name or "").strip()
    if len(clean_source) < 2 or len(clean_source) > 100:
        return None, "Income source name must be between 2 and 100 characters."
    try:
        amount = to_decimal(amount_raw)
        if amount <= Decimal("0.00"):
            return None, "Income amount must be greater than PKR 0.00."
        rec_date = parse_client_date(received_date_str)
    except ValueError as exc:
        return None, str(exc)

    rec = IncomeRecord(
        user_id=user_id,
        year=rec_date.year,
        month=rec_date.month,
        source_name=clean_source,
        amount=amount,
        received_date=rec_date,
    )
    db.session.add(rec)
    db.session.commit()
    return rec, None


def upsert_category_limit(
    user_id: str,
    category_id: str,
    year: int,
    month: int,
    limit_amount_raw,
) -> tuple[CategoryBudgetLimit | None, str | None]:
    """Set or update a category-wise monthly budget limit."""
    cat = verify_category_access(user_id, category_id)
    if not cat:
        return None, "Category not found."

    try:
        limit_amt = to_decimal(limit_amount_raw)
        if limit_amt <= Decimal("0.00"):
            return None, "Category limit must be greater than PKR 0.00."
    except ValueError:
        return None, "Invalid category limit amount."

    row = CategoryBudgetLimit.query.filter_by(
        user_id=user_id, category_id=category_id, year=year, month=month
    ).first()
    if row:
        row.limit_amount = limit_amt
    else:
        row = CategoryBudgetLimit(
            user_id=user_id,
            category_id=category_id,
            year=year,
            month=month,
            limit_amount=limit_amt,
        )
        db.session.add(row)
    db.session.commit()
    return row, None


def create_expense(
    user_id: str,
    amount_raw,
    category_id: str,
    expense_date_str: str | None,
    note: str | None = None,
    trip_id: str | None = None,
) -> tuple[Expense | None, str | None]:
    """
    Create a single-source expense entry after verifying category & trip ownership (IDOR defense).
    Gracefully succeeds even when no monthly budget is configured yet (NO_BUDGET state).
    """
    try:
        amount = to_decimal(amount_raw)
    except ValueError:
        return None, "Please enter a valid numeric PKR amount."

    if amount <= Decimal("0.00"):
        return None, "Expense amount must be greater than PKR 0.00."

    cat = verify_category_access(user_id, category_id)
    if not cat:
        return None, "Selected category does not exist or is not accessible."

    clean_trip_id = (trip_id or "").strip() or None
    if clean_trip_id:
        trip = Trip.query.filter_by(id=clean_trip_id, user_id=user_id).first()
        if not trip:
            return None, "Selected trip does not exist or does not belong to your account."

    try:
        exp_date = parse_client_date(expense_date_str)
    except ValueError as exc:
        return None, str(exc)

    clean_note = (note or "").strip()[:255] or None

    expense = Expense(
        user_id=user_id,
        category_id=cat.id,
        trip_id=clean_trip_id,
        amount=amount,
        expense_date=exp_date,
        note=clean_note,
    )
    db.session.add(expense)
    db.session.commit()
    return expense, None


def update_expense(
    user_id: str,
    expense_id: str,
    amount_raw,
    category_id: str,
    expense_date_str: str,
    note: str | None = None,
    trip_id: str | None = None,
) -> tuple[Expense | None, str | None]:
    """Update an owned expense record and trigger dynamic balance recalculation."""
    expense = Expense.query.filter_by(id=expense_id, user_id=user_id).first()
    if not expense:
        return None, "Expense record not found."

    try:
        amount = to_decimal(amount_raw)
    except ValueError:
        return None, "Please enter a valid numeric PKR amount."

    if amount <= Decimal("0.00"):
        return None, "Expense amount must be greater than PKR 0.00."

    cat = verify_category_access(user_id, category_id)
    if not cat:
        return None, "Selected category does not exist or is not accessible."

    clean_trip_id = (trip_id or "").strip() or None
    if clean_trip_id:
        trip = Trip.query.filter_by(id=clean_trip_id, user_id=user_id).first()
        if not trip:
            return None, "Selected trip was not found."

    try:
        exp_date = parse_client_date(expense_date_str)
    except ValueError as exc:
        return None, str(exc)

    expense.amount = amount
    expense.category_id = cat.id
    expense.trip_id = clean_trip_id
    expense.expense_date = exp_date
    expense.note = (note or "").strip()[:255] or None
    db.session.commit()
    return expense, None


def delete_expense(user_id: str, expense_id: str) -> bool:
    """Delete an owned expense record."""
    expense = Expense.query.filter_by(id=expense_id, user_id=user_id).first()
    if not expense:
        return False
    db.session.delete(expense)
    db.session.commit()
    return True


def compute_monthly_summary(user_id: str, year: int, month: int) -> dict:
    """
    Compute complete monthly financial KPIs, Alert State Machine, Net Savings,
    Category-wise breakdown, Planned vs. Actual category limits, and actionable insights.
    All values are computed dynamically from source rows with exact Decimal math.
    """
    start_date, next_month_start = get_month_window(year, month)

    budget = Budget.query.filter_by(user_id=user_id, year=year, month=month).first()
    income_records = (
        IncomeRecord.query.filter_by(user_id=user_id, year=year, month=month)
        .order_by(IncomeRecord.received_date.desc())
        .all()
    )
    expenses = (
        Expense.query.filter(
            Expense.user_id == user_id,
            Expense.expense_date >= start_date,
            Expense.expense_date < next_month_start,
        )
        .order_by(Expense.expense_date.desc(), Expense.created_at.desc())
        .all()
    )

    total_spent = sum((to_decimal(e.amount) for e in expenses), Decimal("0.00"))
    trip_linked_spent = sum(
        (to_decimal(e.amount) for e in expenses if e.trip_id is not None),
        Decimal("0.00"),
    )
    routine_spent = total_spent - trip_linked_spent

    base_income = (
        to_decimal(budget.income_amount)
        if (budget and budget.income_amount is not None)
        else Decimal("0.00")
    )
    extra_income = sum((to_decimal(r.amount) for r in income_records), Decimal("0.00"))
    total_income = base_income + extra_income
    has_income = (budget and budget.income_amount is not None) or len(income_records) > 0

    if budget:
        budget_amount = to_decimal(budget.budget_amount)
        remaining_budget = budget_amount - total_spent
        alert_pct = int(budget.alert_threshold_percent or 80)
        utilization_pct = (
            ((total_spent / budget_amount) * Decimal("100")).quantize(
                Decimal("0.1"), rounding=ROUND_HALF_UP
            )
            if budget_amount > Decimal("0.00")
            else Decimal("0.0")
        )
        threshold_amount = (budget_amount * Decimal(alert_pct)) / Decimal("100")

        if total_spent > budget_amount:
            alert_state = "OVER_BUDGET"
            excess_pkr = total_spent - budget_amount
            alert_message = (
                f"Over Budget Alert: You have exceeded your {MONTH_NAMES[month]} {year} budget "
                f"by PKR {excess_pkr:,.2f} ({utilization_pct}% used)."
            )
        elif total_spent >= threshold_amount:
            alert_state = "NEAR_LIMIT"
            alert_message = (
                f"Near Limit Warning: You have reached {utilization_pct}% of your monthly budget "
                f"(Alert threshold: {alert_pct}%). Remaining: PKR {remaining_budget:,.2f}."
            )
        else:
            alert_state = "NORMAL"
            alert_message = (
                f"On Track: You have used {utilization_pct}% of your monthly budget. "
                f"PKR {remaining_budget:,.2f} remaining."
            )
    else:
        budget_amount = Decimal("0.00")
        remaining_budget = Decimal("0.00")
        alert_pct = 80
        utilization_pct = Decimal("0.0")
        alert_state = "NO_BUDGET"
        alert_message = (
            f"No monthly budget is set for {MONTH_NAMES[month]} {year} yet. "
            "Your expenses are being logged safely—configure a budget anytime."
        )

    net_savings = (total_income - total_spent) if has_income else None

    # Category totals & per-category budget limit comparisons
    cat_limits_map = {
        cl.category_id: to_decimal(cl.limit_amount)
        for cl in CategoryBudgetLimit.query.filter_by(
            user_id=user_id, year=year, month=month
        ).all()
    }
    user_cats = {c.id: c for c in get_user_categories(user_id, include_inactive=True)}

    cat_totals: dict[str, dict] = {}
    for e in expenses:
        cid = e.category_id
        cat_obj = e.category or user_cats.get(cid)
        cname = cat_obj.name if cat_obj else "Other"
        if cid not in cat_totals:
            cat_totals[cid] = {
                "category_id": cid,
                "category_name": cname,
                "amount": Decimal("0.00"),
                "count": 0,
            }
        cat_totals[cid]["amount"] += to_decimal(e.amount)
        cat_totals[cid]["count"] += 1

    # Also include categories that have a planned limit even if actual spent is 0
    for cid, limit_amt in cat_limits_map.items():
        if cid not in cat_totals and cid in user_cats:
            cat_totals[cid] = {
                "category_id": cid,
                "category_name": user_cats[cid].name,
                "amount": Decimal("0.00"),
                "count": 0,
            }

    category_breakdown = []
    for cid, info in sorted(
        cat_totals.items(), key=lambda item: item[1]["amount"], reverse=True
    ):
        amt = info["amount"]
        share_pct = (
            ((amt / total_spent) * Decimal("100")).quantize(
                Decimal("0.1"), rounding=ROUND_HALF_UP
            )
            if total_spent > Decimal("0.00")
            else Decimal("0.0")
        )
        planned_limit = cat_limits_map.get(cid)
        limit_variance = (planned_limit - amt) if planned_limit is not None else None
        limit_pct = (
            ((amt / planned_limit) * Decimal("100")).quantize(
                Decimal("0.1"), rounding=ROUND_HALF_UP
            )
            if (planned_limit and planned_limit > Decimal("0.00"))
            else None
        )
        category_breakdown.append(
            {
                "category_id": cid,
                "category_name": info["category_name"],
                "amount": amt,
                "count": info["count"],
                "share_percent": share_pct,
                "planned_limit": planned_limit,
                "limit_variance": limit_variance,
                "limit_utilization_percent": limit_pct,
                "is_over_category_limit": (
                    limit_variance is not None and limit_variance < Decimal("0.00")
                ),
            }
        )

    # Generate actionable financial insights
    insights = []
    if category_breakdown and total_spent > Decimal("0.00"):
        top_cat = category_breakdown[0]
        insights.append(
            f"Top Spending Category: {top_cat['category_name']} accounts for "
            f"{top_cat['share_percent']}% (PKR {top_cat['amount']:,.2f}) of your monthly spending."
        )
    if trip_linked_spent > Decimal("0.00"):
        insights.append(
            f"Single-Source Trip Ledger: PKR {trip_linked_spent:,.2f} of your monthly total comes "
            f"from trip-linked expenses (Routine household expenses: PKR {routine_spent:,.2f})."
        )
    for cb in category_breakdown:
        if cb["is_over_category_limit"]:
            over_by = abs(cb["limit_variance"])
            insights.append(
                f"Category Limit Exceeded: {cb['category_name']} is over its planned category cap "
                f"(PKR {cb['planned_limit']:,.2f}) by PKR {over_by:,.2f}."
            )
    if has_income and net_savings is not None:
        if net_savings >= Decimal("0.00"):
            savings_rate = (
                ((net_savings / total_income) * Decimal("100")).quantize(
                    Decimal("0.1"), rounding=ROUND_HALF_UP
                )
                if total_income > Decimal("0.00")
                else Decimal("0.0")
            )
            insights.append(
                f"Positive Net Savings: You are saving PKR {net_savings:,.2f} "
                f"({savings_rate}% of your PKR {total_income:,.2f} monthly income)."
            )
        else:
            insights.append(
                f"Deficit Warning: Monthly expenses exceed recorded income by PKR {abs(net_savings):,.2f}."
            )

    return {
        "year": year,
        "month": month,
        "month_name": MONTH_NAMES[month],
        "currency": "PKR",
        "has_budget": budget is not None,
        "budget": budget,
        "budget_amount": budget_amount,
        "base_income": base_income,
        "extra_income": extra_income,
        "total_income": total_income,
        "has_income": has_income,
        "income_records": income_records,
        "total_spent": total_spent,
        "routine_spent": routine_spent,
        "trip_linked_spent": trip_linked_spent,
        "remaining_budget": remaining_budget,
        "net_savings": net_savings,
        "alert_threshold_percent": alert_pct,
        "utilization_percent": utilization_pct,
        "alert_state": alert_state,
        "alert_message": alert_message,
        "transaction_count": len(expenses),
        "category_breakdown": category_breakdown,
        "recent_expenses": expenses[:8],
        "all_expenses": expenses,
        "insights": insights,
    }
