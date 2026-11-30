"""
Pakistan Destination, Trip & TripBudgetItem Models (app/models/trip.py)
Implements rich Pakistan destination benchmarks (Economy/Standard/Comfort tiers + Bus/Car/Air transport),
Trips with status & confirmation workflow, and atomic 5-category TripBudgetItems.
"""

import uuid
from datetime import datetime, timezone
from decimal import Decimal
from app.extensions import db


def _utc_now():
    return datetime.now(timezone.utc)


def _new_uuid() -> str:
    return str(uuid.uuid4())


class Destination(db.Model):
    """Curated Pakistan travel destinations with realistic PKR cost benchmarks."""

    __tablename__ = "destinations"

    id = db.Column(db.String(36), primary_key=True, default=_new_uuid)
    slug = db.Column(db.String(80), nullable=False, unique=True, index=True)
    name = db.Column(db.String(120), nullable=False, unique=True)
    region = db.Column(db.String(80), nullable=False)
    best_season = db.Column(db.String(100), nullable=False)
    recommended_days = db.Column(db.Integer, nullable=False, default=4)
    altitude_meters = db.Column(db.Integer, nullable=True)

    # Daily per-person PKR benchmarks (Accommodation + Food + Local Activities)
    daily_economy_pkr = db.Column(db.Numeric(12, 2), nullable=False)
    daily_standard_pkr = db.Column(db.Numeric(12, 2), nullable=False)
    daily_comfort_pkr = db.Column(db.Numeric(12, 2), nullable=False)

    # Round-trip transport benchmarks in PKR
    transport_bus_pkr = db.Column(db.Numeric(12, 2), nullable=False)  # Per person
    transport_car_pkr = db.Column(db.Numeric(12, 2), nullable=False)  # Per vehicle (up to 4)
    transport_air_pkr = db.Column(db.Numeric(12, 2), nullable=False, default=0)  # Per person (0 if no airport)

    highlights = db.Column(db.String(300), nullable=False)
    description = db.Column(db.Text, nullable=False)
    travel_tips = db.Column(db.String(300), nullable=True)


class Trip(db.Model):
    """User-created Pakistan Trip or Event Budget Plan."""

    __tablename__ = "trips"
    __table_args__ = (
        db.CheckConstraint("travelers >= 1", name="ck_trips_travelers_min_1"),
        db.CheckConstraint("budget_cap > 0", name="ck_trips_budget_cap_positive"),
        db.CheckConstraint(
            "alert_threshold_percent >= 1 AND alert_threshold_percent <= 100",
            name="ck_trips_alert_pct",
        ),
    )

    VALID_STATUSES = ("planned", "ongoing", "completed")
    VALID_STYLES = ("economy", "standard", "comfort")
    VALID_TRANSPORTS = ("bus", "car", "train", "air")

    id = db.Column(db.String(36), primary_key=True, default=_new_uuid)
    user_id = db.Column(
        db.String(36),
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    destination_id = db.Column(
        db.String(36),
        db.ForeignKey("destinations.id", ondelete="SET NULL"),
        nullable=True,
    )
    destination = db.Column(db.String(150), nullable=False)
    departure_city = db.Column(db.String(80), nullable=False, default="Islamabad")
    start_date = db.Column(db.Date, nullable=True)
    end_date = db.Column(db.Date, nullable=True)
    travelers = db.Column(db.Integer, nullable=False, default=1)
    travel_style = db.Column(db.String(30), nullable=False, default="standard")
    transport_mode = db.Column(db.String(30), nullable=False, default="bus")
    budget_cap = db.Column(db.Numeric(12, 2), nullable=False)
    alert_threshold_percent = db.Column(db.Integer, nullable=False, default=80)
    currency = db.Column(db.String(3), nullable=False, default="PKR")
    status = db.Column(db.String(20), nullable=False, default="planned")
    is_confirmed = db.Column(db.Boolean, nullable=False, default=False)
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=_utc_now)
    updated_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=_utc_now,
        onupdate=_utc_now,
    )

    destination_ref = db.relationship("Destination", lazy="joined")
    budget_items = db.relationship(
        "TripBudgetItem",
        backref="trip",
        cascade="all, delete-orphan",
        lazy="select",
    )
    expenses = db.relationship(
        "Expense",
        back_populates="trip",
        passive_deletes=True,
        lazy="dynamic",
    )

    @property
    def duration_days(self) -> int:
        if self.start_date and self.end_date and self.end_date >= self.start_date:
            return (self.end_date - self.start_date).days + 1
        if self.destination_ref:
            return self.destination_ref.recommended_days
        return 3


class TripBudgetItem(db.Model):
    """
    Pre-trip cost estimates across the 5 travel cost categories:
    Transport, Accommodation, Food, Activities, Other.
    Strictly pre-trip estimates—never counted as actual monthly spending.
    """

    __tablename__ = "trip_budget_items"
    __table_args__ = (
        db.UniqueConstraint("trip_id", "cost_category", name="uq_trip_cost_category"),
        db.CheckConstraint("estimated_amount >= 0", name="ck_trip_item_non_negative"),
    )

    COST_CATEGORIES = ("Transport", "Accommodation", "Food", "Activities", "Other")

    id = db.Column(db.String(36), primary_key=True, default=_new_uuid)
    trip_id = db.Column(
        db.String(36),
        db.ForeignKey("trips.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    cost_category = db.Column(db.String(40), nullable=False)
    estimated_amount = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    notes = db.Column(db.String(200), nullable=True)
