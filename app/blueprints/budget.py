"""
Monthly Budget Manager, Categories, Expenses, Dashboard & PDF Report Blueprint (app/blueprints/budget.py)
Implements all Module B requirements:
- Protected Personal Dashboard with Month/Year switcher & 4-state Alert State Machine
- Monthly Budget & Income Setup (base income + itemized income records)
- 9 Pakistan-household starter categories + private custom categories + per-category limits
- Expense CRUD & multi-filter history (Month/Year, Category, Trip, Search keyword)
- Monthly Summary Reports & Downloadable ReportLab PDF Statement
"""

from datetime import date
from decimal import Decimal
from flask import (
    Blueprint,
    Response,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)
from app.extensions import db, to_decimal
from app.models.budget import (
    Category,
    CategoryBudgetLimit,
    Expense,
    IncomeRecord,
)
from app.models.trip import Trip
from app.services.auth_service import get_current_user, login_required
from app.services.budget_service import (
    MONTH_NAMES,
    add_income_record,
    compute_monthly_summary,
    create_custom_category,
    create_expense,
    delete_expense,
    get_month_window,
    get_user_categories,
    update_expense,
    upsert_category_limit,
    upsert_monthly_budget,
)
from app.services.pdf_service import generate_monthly_budget_pdf

budget_bp = Blueprint("budget", __name__)


def _resolve_year_month() -> tuple[int, int]:
    today = date.today()
    try:
        year = int(request.args.get("year") or request.form.get("year") or today.year)
        month = int(request.args.get("month") or request.form.get("month") or today.month)
        if not (2000 <= year <= 2100) or not (1 <= month <= 12):
            return today.year, today.month
        return year, month
    except (ValueError, TypeError):
        return today.year, today.month


@budget_bp.route("/dashboard")
@login_required
def dashboard():
    user = get_current_user()
    year, month = _resolve_year_month()
    summary = compute_monthly_summary(user.id, year, month)
    active_trips = (
        Trip.query.filter_by(user_id=user.id)
        .order_by(Trip.created_at.desc())
        .limit(4)
        .all()
    )
    categories = get_user_categories(user.id)
    return render_template(
        "budget/dashboard.html",
        summary=summary,
        active_trips=active_trips,
        categories=categories,
        month_names=MONTH_NAMES,
    )


@budget_bp.route("/budget", methods=["GET", "POST"])
@login_required
def setup():
    user = get_current_user()
    year, month = _resolve_year_month()

    if request.method == "POST":
        budget_amount = request.form.get("budget_amount", "")
        income_amount = request.form.get("income_amount", "")
        alert_threshold = request.form.get("alert_threshold_percent", "80")

        _budget, error = upsert_monthly_budget(
            user.id, year, month, budget_amount, income_amount, alert_threshold
        )
        if error:
            flash(error, "danger")
        else:
            flash(
                f"Monthly budget for {MONTH_NAMES[month]} {year} saved successfully.",
                "success",
            )
            return redirect(url_for("budget.dashboard", year=year, month=month))

    summary = compute_monthly_summary(user.id, year, month)
    categories = get_user_categories(user.id)
    cat_limits = {
        cl.category_id: cl.limit_amount
        for cl in CategoryBudgetLimit.query.filter_by(
            user_id=user.id, year=year, month=month
        ).all()
    }
    return render_template(
        "budget/setup.html",
        summary=summary,
        categories=categories,
        cat_limits=cat_limits,
        month_names=MONTH_NAMES,
    )


@budget_bp.route("/budget/income/add", methods=["POST"])
@login_required
def add_income():
    user = get_current_user()
    source_name = request.form.get("source_name", "")
    amount = request.form.get("amount", "")
    received_date = request.form.get("received_date", "")

    rec, error = add_income_record(user.id, source_name, amount, received_date)
    if error:
        flash(error, "danger")
        return redirect(url_for("budget.setup"))

    flash(f"Added income source '{rec.source_name}' (PKR {rec.amount:,.2f}).", "success")
    return redirect(
        url_for("budget.setup", year=rec.year, month=rec.month)
    )


@budget_bp.route("/budget/income/<income_id>/delete", methods=["POST"])
@login_required
def delete_income(income_id: str):
    user = get_current_user()
    rec = IncomeRecord.query.filter_by(id=income_id, user_id=user.id).first()
    if not rec:
        abort(404)
    year, month = rec.year, rec.month
    db.session.delete(rec)
    db.session.commit()
    flash("Income record removed.", "info")
    return redirect(url_for("budget.setup", year=year, month=month))


@budget_bp.route("/categories", methods=["GET", "POST"])
@login_required
def categories():
    user = get_current_user()
    year, month = _resolve_year_month()

    if request.method == "POST":
        name = request.form.get("name", "")
        icon = request.form.get("icon", "tag")
        cat, error = create_custom_category(user.id, name, icon)
        if error:
            flash(error, "danger")
        else:
            flash(f"Custom category '{cat.name}' created.", "success")
        return redirect(url_for("budget.categories", year=year, month=month))

    all_cats = get_user_categories(user.id, include_inactive=True)
    default_cats = [c for c in all_cats if c.is_default]
    custom_cats = [c for c in all_cats if not c.is_default]
    cat_limits = {
        cl.category_id: cl.limit_amount
        for cl in CategoryBudgetLimit.query.filter_by(
            user_id=user.id, year=year, month=month
        ).all()
    }
    return render_template(
        "budget/categories.html",
        default_categories=default_cats,
        custom_categories=custom_cats,
        all_categories=all_cats,
        cat_limits=cat_limits,
        year=year,
        month=month,
        month_names=MONTH_NAMES,
    )


@budget_bp.route("/categories/<category_id>/delete", methods=["POST"])
@login_required
def delete_custom_category(category_id: str):
    user = get_current_user()
    cat = Category.query.filter_by(id=category_id, user_id=user.id, is_default=False).first()
    if not cat:
        abort(404)

    linked_count = Expense.query.filter_by(user_id=user.id, category_id=cat.id).count()
    if linked_count > 0:
        cat.is_active = not cat.is_active
        db.session.commit()
        state_str = "enabled" if cat.is_active else "archived (has linked expenses)"
        flash(f"Category '{cat.name}' {state_str}.", "info")
    else:
        db.session.delete(cat)
        db.session.commit()
        flash(f"Custom category '{cat.name}' deleted.", "info")
    return redirect(url_for("budget.categories"))


@budget_bp.route("/categories/limits", methods=["POST"])
@login_required
def save_category_limit():
    user = get_current_user()
    year, month = _resolve_year_month()
    category_id = request.form.get("category_id", "")
    limit_amount = request.form.get("limit_amount", "")

    row, error = upsert_category_limit(user.id, category_id, year, month, limit_amount)
    if error:
        flash(error, "danger")
    else:
        flash(
            f"Saved category limit of PKR {row.limit_amount:,.2f} for {MONTH_NAMES[month]} {year}.",
            "success",
        )
    return redirect(url_for("budget.categories", year=year, month=month))


@budget_bp.route("/expenses")
@login_required
def expenses():
    user = get_current_user()
    today = date.today()

    year_param = request.args.get("year")
    month_param = request.args.get("month")
    category_id = (request.args.get("category_id") or "").strip()
    trip_id = (request.args.get("trip_id") or "").strip()
    search_q = (request.args.get("q") or "").strip()
    page = max(1, int(request.args.get("page", 1) or 1))
    per_page = current_app.config.get("EXPENSES_PER_PAGE", 15)

    query = Expense.query.filter_by(user_id=user.id)

    selected_year = None
    selected_month = None
    if year_param and year_param.isdigit():
        selected_year = int(year_param)
    if month_param and month_param.isdigit():
        selected_month = int(month_param)

    if selected_year and selected_month and (1 <= selected_month <= 12):
        start_d, next_d = get_month_window(selected_year, selected_month)
        query = query.filter(Expense.expense_date >= start_d, Expense.expense_date < next_d)
    elif selected_year:
        query = query.filter(
            Expense.expense_date >= date(selected_year, 1, 1),
            Expense.expense_date < date(selected_year + 1, 1, 1),
        )

    if category_id:
        query = query.filter(Expense.category_id == category_id)
    if trip_id:
        query = query.filter(Expense.trip_id == trip_id)
    if search_q:
        query = query.filter(Expense.note.ilike(f"%{search_q}%"))

    ordered_query = query.order_by(Expense.expense_date.desc(), Expense.created_at.desc())
    all_matching = ordered_query.all()
    filtered_subtotal = sum((to_decimal(e.amount) for e in all_matching), Decimal("0.00"))
    total_count = len(all_matching)

    start_idx = (page - 1) * per_page
    paginated_items = all_matching[start_idx : start_idx + per_page]
    total_pages = max(1, (total_count + per_page - 1) // per_page)

    categories_list = get_user_categories(user.id, include_inactive=True)
    user_trips = Trip.query.filter_by(user_id=user.id).order_by(Trip.created_at.desc()).all()

    return render_template(
        "budget/expenses.html",
        expenses=paginated_items,
        filtered_subtotal=filtered_subtotal,
        total_count=total_count,
        page=page,
        total_pages=total_pages,
        selected_year=selected_year or "",
        selected_month=selected_month or "",
        selected_category_id=category_id,
        selected_trip_id=trip_id,
        search_q=search_q,
        current_year=today.year,
        categories=categories_list,
        trips=user_trips,
        month_names=MONTH_NAMES,
    )


@budget_bp.route("/expenses/new", methods=["GET", "POST"])
@login_required
def new_expense():
    user = get_current_user()
    categories_list = get_user_categories(user.id)
    user_trips = Trip.query.filter_by(user_id=user.id).order_by(Trip.created_at.desc()).all()
    preselected_trip_id = request.args.get("trip_id", "")

    if request.method == "POST":
        amount = request.form.get("amount", "")
        category_id = request.form.get("category_id", "")
        expense_date = request.form.get("expense_date", "")
        note = request.form.get("note", "")
        trip_id = request.form.get("trip_id", "")

        # Optional quick inline custom category creation
        new_cat_name = (request.form.get("new_category_name") or "").strip()
        if new_cat_name:
            new_cat, cat_err = create_custom_category(user.id, new_cat_name)
            if cat_err:
                flash(cat_err, "danger")
                return render_template(
                    "budget/expense_form.html",
                    expense=None,
                    categories=categories_list,
                    trips=user_trips,
                    preselected_trip_id=trip_id,
                ), 400
            category_id = new_cat.id

        expense, error = create_expense(
            user.id, amount, category_id, expense_date, note, trip_id
        )
        if error:
            flash(error, "danger")
            return render_template(
                "budget/expense_form.html",
                expense=None,
                categories=categories_list,
                trips=user_trips,
                preselected_trip_id=trip_id,
            ), 400

        flash(
            f"Logged expense of PKR {expense.amount:,.2f} under {expense.category.name}.",
            "success",
        )
        if expense.trip_id and request.form.get("return_to_trip") == "1":
            return redirect(url_for("trips.detail", trip_id=expense.trip_id))
        return redirect(
            url_for(
                "budget.dashboard",
                year=expense.expense_date.year,
                month=expense.expense_date.month,
            )
        )

    return render_template(
        "budget/expense_form.html",
        expense=None,
        categories=categories_list,
        trips=user_trips,
        preselected_trip_id=preselected_trip_id,
    )


@budget_bp.route("/expenses/<expense_id>/edit", methods=["GET", "POST"])
@login_required
def edit_expense(expense_id: str):
    user = get_current_user()
    expense = Expense.query.filter_by(id=expense_id, user_id=user.id).first()
    if not expense:
        abort(404)

    categories_list = get_user_categories(user.id, include_inactive=True)
    user_trips = Trip.query.filter_by(user_id=user.id).order_by(Trip.created_at.desc()).all()

    if request.method == "POST":
        amount = request.form.get("amount", "")
        category_id = request.form.get("category_id", "")
        expense_date = request.form.get("expense_date", "")
        note = request.form.get("note", "")
        trip_id = request.form.get("trip_id", "")

        updated, error = update_expense(
            user.id, expense.id, amount, category_id, expense_date, note, trip_id
        )
        if error:
            flash(error, "danger")
            return render_template(
                "budget/expense_form.html",
                expense=expense,
                categories=categories_list,
                trips=user_trips,
                preselected_trip_id=expense.trip_id or "",
            ), 400

        flash("Expense updated and monthly balance recalculated.", "success")
        return redirect(
            url_for(
                "budget.expenses",
                year=updated.expense_date.year,
                month=updated.expense_date.month,
            )
        )

    return render_template(
        "budget/expense_form.html",
        expense=expense,
        categories=categories_list,
        trips=user_trips,
        preselected_trip_id=expense.trip_id or "",
    )


@budget_bp.route("/expenses/<expense_id>/delete", methods=["POST"])
@login_required
def remove_expense(expense_id: str):
    user = get_current_user()
    ok = delete_expense(user.id, expense_id)
    if not ok:
        abort(404)
    flash("Expense deleted and balances updated.", "info")
    return redirect(request.referrer or url_for("budget.expenses"))


@budget_bp.route("/reports")
@login_required
def reports():
    user = get_current_user()
    year, month = _resolve_year_month()
    summary = compute_monthly_summary(user.id, year, month)
    return render_template(
        "budget/reports.html",
        summary=summary,
        month_names=MONTH_NAMES,
    )


@budget_bp.route("/reports/monthly/<int:year>/<int:month>/pdf")
@login_required
def download_monthly_pdf(year: int, month: int):
    if not (2000 <= year <= 2100) or not (1 <= month <= 12):
        abort(400)
    user = get_current_user()
    summary = compute_monthly_summary(user.id, year, month)
    pdf_bytes = generate_monthly_budget_pdf(user, summary)
    filename = f"Smart_Life_Planner_Monthly_Report_{year}_{month:02d}.pdf"
    return Response(
        pdf_bytes,
        mimetype="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
