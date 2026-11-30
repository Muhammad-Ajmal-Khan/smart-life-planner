"""
Authentication, Password Recovery & Profile Service (app/services/auth_service.py)
Implements secure password hashing, 3-field registration, login verification,
30-minute single-use SHA-256 password reset tokens, change password, and optional
lifestyle profile attributes (role, marital_status).
"""

import hashlib
import re
import secrets
from datetime import datetime, timedelta, timezone
from functools import wraps
from flask import current_app, flash, g, redirect, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash
from app.extensions import db
from app.models.user import PasswordResetToken, User

EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")


def _hash_token(raw_token: str) -> str:
    """Compute SHA-256 hex digest so plaintext reset tokens are never stored in SQLite."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def register_user(
    name: str,
    email: str,
    password: str,
    role: str | None = None,
    marital_status: str | None = None,
) -> tuple[User | None, str | None]:
    """Validate and register a new user account."""
    clean_name = (name or "").strip()
    clean_email = (email or "").strip().lower()

    if len(clean_name) < 2 or len(clean_name) > 100:
        return None, "Name must be between 2 and 100 characters."
    if not EMAIL_REGEX.match(clean_email):
        return None, "Please enter a valid email address."
    if not password or len(password) < 8:
        return None, "Password must be at least 8 characters long."

    if role and role not in User.VALID_ROLES:
        return None, f"Role must be one of: {', '.join(User.VALID_ROLES)}."
    if marital_status and marital_status not in User.VALID_MARITAL_STATUSES:
        return None, f"Marital status must be one of: {', '.join(User.VALID_MARITAL_STATUSES)}."

    existing = User.query.filter(db.func.lower(User.email) == clean_email).first()
    if existing:
        return None, "An account with this email address is already registered."

    user = User(
        name=clean_name,
        email=clean_email,
        password_hash=generate_password_hash(password),
        role=role or None,
        marital_status=marital_status or None,
    )
    db.session.add(user)
    db.session.commit()
    return user, None


def authenticate_user(email: str, password: str) -> tuple[User | None, str | None]:
    """Verify email & password credentials."""
    clean_email = (email or "").strip().lower()
    if not clean_email or not password:
        return None, "Email and password are required."

    user = User.query.filter(db.func.lower(User.email) == clean_email).first()
    if not user or not check_password_hash(user.password_hash, password):
        return None, "Invalid email or password. Please try again."

    return user, None


def login_session(user: User) -> None:
    """Establish persistent HttpOnly session for authenticated user."""
    session.clear()
    session.permanent = True
    session["user_id"] = user.id


def logout_session() -> None:
    """Clear active user session."""
    session.clear()


def get_current_user() -> User | None:
    """Load current user from verified session cookie."""
    user_id = session.get("user_id")
    if not user_id:
        return None
    return db.session.get(User, user_id)


def login_required(view_func):
    """Decorator protecting personal budgets, trips, expenses, and PDF reports."""

    @wraps(view_func)
    def wrapped(*args, **kwargs):
        user = get_current_user()
        if user is None:
            flash("Please log in to access your personal Smart Life Planner workspace.", "warning")
            return redirect(url_for("auth.login", next=request.path))
        return view_func(*args, **kwargs)

    return wrapped


def create_password_reset_token(email: str) -> tuple[str | None, User | None]:
    """
    Generate a 30-minute single-use password reset token.
    Stores only the SHA-256 hash in SQLite and returns the raw URL-safe token.
    """
    clean_email = (email or "").strip().lower()
    user = User.query.filter(db.func.lower(User.email) == clean_email).first()
    if not user:
        return None, None

    raw_token = secrets.token_urlsafe(32)
    expiry_minutes = current_app.config.get("PASSWORD_RESET_EXPIRY_MINUTES", 30)
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=expiry_minutes)

    token_row = PasswordResetToken(
        user_id=user.id,
        token_hash=_hash_token(raw_token),
        expires_at=expires_at,
    )
    db.session.add(token_row)
    db.session.commit()
    return raw_token, user


def reset_password_with_token(raw_token: str, new_password: str) -> tuple[bool, str]:
    """Validate single-use 30-minute reset token, update password hash, and consume token."""
    if not raw_token:
        return False, "Invalid or missing password reset token."
    if not new_password or len(new_password) < 8:
        return False, "New password must be at least 8 characters long."

    token_hash = _hash_token(raw_token)
    token_row = PasswordResetToken.query.filter_by(token_hash=token_hash).first()

    if not token_row or not token_row.is_valid():
        return False, "This password reset link is invalid or has expired (30-minute limit)."

    user = db.session.get(User, token_row.user_id)
    if not user:
        return False, "Associated user account was not found."

    user.password_hash = generate_password_hash(new_password)
    token_row.used_at = datetime.now(timezone.utc)
    db.session.commit()
    return True, "Your password has been reset successfully. You can now log in."


def change_user_password(
    user: User, current_password: str, new_password: str
) -> tuple[bool, str]:
    """In-app password change verifying the current password first."""
    if not current_password or not check_password_hash(user.password_hash, current_password):
        return False, "Your current password is incorrect."
    if not new_password or len(new_password) < 8:
        return False, "New password must be at least 8 characters long."
    if current_password == new_password:
        return False, "New password must be different from your current password."

    user.password_hash = generate_password_hash(new_password)
    db.session.commit()
    return True, "Password updated successfully."


def update_user_profile(
    user: User,
    name: str,
    role: str | None = None,
    marital_status: str | None = None,
) -> tuple[bool, str]:
    """Update user's display name and optional lifestyle context attributes."""
    clean_name = (name or "").strip()
    if len(clean_name) < 2 or len(clean_name) > 100:
        return False, "Name must be between 2 and 100 characters."

    clean_role = (role or "").strip() or None
    clean_marital = (marital_status or "").strip() or None

    if clean_role and clean_role not in User.VALID_ROLES:
        return False, f"Invalid role. Allowed values: {', '.join(User.VALID_ROLES)}."
    if clean_marital and clean_marital not in User.VALID_MARITAL_STATUSES:
        return False, f"Invalid marital status. Allowed values: {', '.join(User.VALID_MARITAL_STATUSES)}."

    user.name = clean_name
    user.role = clean_role
    user.marital_status = clean_marital
    db.session.commit()
    return True, "Profile settings saved successfully."
