"""
User & Password Reset Token Models (app/models/user.py)
Implements UUID primary keys, case-insensitive unique email, optional profile attributes
(role, marital_status), and 30-minute single-use SHA-256 password reset tokens.
"""

import uuid
from datetime import datetime, timezone
from app.extensions import db


def _utc_now():
    return datetime.now(timezone.utc)


def _new_uuid() -> str:
    return str(uuid.uuid4())


class User(db.Model):
    __tablename__ = "users"

    VALID_ROLES = ("Student", "Salaried", "Business")
    VALID_MARITAL_STATUSES = ("Single", "Married")

    id = db.Column(db.String(36), primary_key=True, default=_new_uuid)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(255), nullable=False, unique=True, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(30), nullable=True)
    marital_status = db.Column(db.String(20), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=_utc_now)
    updated_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=_utc_now,
        onupdate=_utc_now,
    )

    # Relationships
    reset_tokens = db.relationship(
        "PasswordResetToken",
        backref="user",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )
    budgets = db.relationship(
        "Budget",
        backref="user",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )
    income_records = db.relationship(
        "IncomeRecord",
        backref="user",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )
    custom_categories = db.relationship(
        "Category",
        backref="user",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )
    expenses = db.relationship(
        "Expense",
        backref="user",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )
    trips = db.relationship(
        "Trip",
        backref="user",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )

    def to_safe_dict(self) -> dict:
        """Return user profile summary with password_hash strictly omitted."""
        return {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "role": self.role,
            "marital_status": self.marital_status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class PasswordResetToken(db.Model):
    __tablename__ = "password_reset_tokens"

    id = db.Column(db.String(36), primary_key=True, default=_new_uuid)
    user_id = db.Column(
        db.String(36),
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    token_hash = db.Column(db.String(255), nullable=False, unique=True, index=True)
    expires_at = db.Column(db.DateTime(timezone=True), nullable=False)
    used_at = db.Column(db.DateTime(timezone=True), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=_utc_now)

    def is_valid(self) -> bool:
        """Verify token has not been used and has not passed its 30-minute expiry."""
        if self.used_at is not None:
            return False
        now = _utc_now()
        exp = self.expires_at
        if exp.tzinfo is None:
            exp = exp.replace(tzinfo=timezone.utc)
        return now <= exp
