"""
Monthly Budget, Income, Category, Category Limit & Expense Models (app/models/budget.py)
Implements exact NUMERIC(12, 2) monetary columns, 9 Pakistan-household starter categories +
custom user categories, per-category monthly limits, and single-source expense ledger with
optional trip_id linkage (ON DELETE SET NULL).
"""

import uuid
from datetime import datetime, timezone
from decimal import Decimal
from app.extensions import db


def _utc_now():
    return datetime.now(timezone.utc)


def _new_uuid() -> str:
    return str(uuid.uuid4())


class Budget(db.Model):
    __tablename__ = "budgets"
    __table_args__ = (
        db.UniqueConstraint("user_id", "year", "month", name="uq_budgets_user_year_month"),
        db.CheckConstraint("year >= 2000 AND year <= 2100", name="ck_budgets_year"),
        db.CheckConstraint("month >= 1 AND month <= 12", name="ck_budgets_month"),
        db.CheckConstraint("budget_amount > 0", name="ck_budgets_amount_positive"),
        db.CheckConstraint(
            "alert_threshold_percent >= 1 AND alert_threshold_percent <= 100",
            name="ck_budgets_alert_pct",
        ),
    )

    id = db.Column(db.String(36), primary_key=True, default=_new_uuid)
    user_id = db.Column(
        db.String(36),
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    year = db.Column(db.Integer, nullable=False)
    month = db.Column(db.Integer, nullable=False)
    budget_amount = db.Column(db.Numeric(12, 2), nullable=False)
    income_amount = db.Column(db.Numeric(12, 2), nullable=True)
    alert_threshold_percent = db.Column(db.Integer, nullable=False, default=80)
    currency = db.Column(db.String(3), nullable=False, default="PKR")
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=_utc_now)
    updated_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=_utc_now,
        onupdate=_utc_now,
    )


class IncomeRecord(db.Model):
    """Additional or itemized monthly income sources (salary, freelance, business, rental)."""

    __tablename__ = "income_records"
    __table_args__ = (
        db.CheckConstraint("amount > 0", name="ck_income_records_amount_positive"),
    )

    id = db.Column(db.String(36), primary_key=True, default=_new_uuid)
    user_id = db.Column(
        db.String(36),
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    year = db.Column(db.Integer, nullable=False)
    month = db.Column(db.Integer, nullable=False)
    source_name = db.Column(db.String(100), nullable=False)
    amount = db.Column(db.Numeric(12, 2), nullable=False)
    received_date = db.Column(db.Date, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=_utc_now)


class Category(db.Model):
    """
    9 shared Pakistan-household starter categories (user_id IS NULL, is_default=True)
    plus user-defined private custom categories (user_id IS NOT NULL, is_default=False).
    """

    __tablename__ = "categories"

    id = db.Column(db.String(36), primary_key=True, default=_new_uuid)
    user_id = db.Column(
        db.String(36),
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    name = db.Column(db.String(80), nullable=False)
    category_type = db.Column(db.String(20), nullable=False, default="expense")
    icon = db.Column(db.String(30), nullable=False, default="tag")
    is_default = db.Column(db.Boolean, nullable=False, default=False)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=_utc_now)


class CategoryBudgetLimit(db.Model):
    """Optional per-category monthly budget limit for Planned vs. Actual category comparisons."""

    __tablename__ = "category_budget_limits"
    __table_args__ = (
        db.UniqueConstraint(
            "user_id",
            "category_id",
            "year",
            "month",
            name="uq_cat_limit_user_cat_year_month",
        ),
        db.CheckConstraint("limit_amount > 0", name="ck_cat_limit_positive"),
    )

    id = db.Column(db.String(36), primary_key=True, default=_new_uuid)
    user_id = db.Column(
        db.String(36),
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    category_id = db.Column(
        db.String(36),
        db.ForeignKey("categories.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    year = db.Column(db.Integer, nullable=False)
    month = db.Column(db.Integer, nullable=False)
    limit_amount = db.Column(db.Numeric(12, 2), nullable=False)

    category = db.relationship("Category", lazy="joined")


class Expense(db.Model):
    """
    Single-Source Expense Ledger.
    Every actual expense (including trip-linked spending via trip_id) is stored once here,
    preventing double-counting between the Monthly Budget Dashboard and Trip Summaries.
    """

    __tablename__ = "expenses"
    __table_args__ = (
        db.CheckConstraint("amount > 0", name="ck_expenses_amount_positive"),
        db.Index("ix_expenses_user_date", "user_id", "expense_date"),
        db.Index("ix_expenses_user_cat_date", "user_id", "category_id", "expense_date"),
        db.Index("ix_expenses_user_trip_date", "user_id", "trip_id", "expense_date"),
    )

    id = db.Column(db.String(36), primary_key=True, default=_new_uuid)
    user_id = db.Column(
        db.String(36),
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    category_id = db.Column(
        db.String(36),
        db.ForeignKey("categories.id", ondelete="RESTRICT"),
        nullable=False,
    )
    trip_id = db.Column(
        db.String(36),
        db.ForeignKey("trips.id", ondelete="SET NULL"),
        nullable=True,
    )
    amount = db.Column(db.Numeric(12, 2), nullable=False)
    expense_date = db.Column(db.Date, nullable=False)
    note = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=_utc_now)
    updated_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=_utc_now,
        onupdate=_utc_now,
    )

    category = db.relationship("Category", lazy="joined")
    trip = db.relationship("Trip", back_populates="expenses", lazy="joined")

    def to_dict(self) -> dict:
        amt = Decimal(str(self.amount or "0.00"))
        return {
            "id": self.id,
            "user_id": self.user_id,
            "category_id": self.category_id,
            "category_name": self.category.name if self.category else "Uncategorized",
            "trip_id": self.trip_id,
            "trip_destination": self.trip.destination if self.trip else None,
            "amount": f"{amt:.2f}",
            "currency": "PKR",
            "expense_date": self.expense_date.isoformat() if self.expense_date else None,
            "note": self.note or "",
        }
