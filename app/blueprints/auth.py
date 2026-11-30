"""
Authentication, Password Recovery & Profile Blueprint (app/blueprints/auth.py)
Handles Registration, Login, Logout, Forgot/Reset Password (30-min single-use SHA-256 token),
Change Password, and Optional Profile Context (role, marital_status).
"""

from flask import Blueprint, flash, redirect, render_template, request, url_for
from app.models.user import User
from app.services.auth_service import (
    authenticate_user,
    change_user_password,
    create_password_reset_token,
    get_current_user,
    login_required,
    login_session,
    logout_session,
    register_user,
    reset_password_with_token,
    update_user_profile,
)

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/auth/register", methods=["GET", "POST"])
@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if get_current_user():
        return redirect(url_for("budget.dashboard"))

    if request.method == "POST":
        name = request.form.get("name", "")
        email = request.form.get("email", "")
        password = request.form.get("password", "")
        role = request.form.get("role") or None
        marital_status = request.form.get("marital_status") or None

        user, error = register_user(name, email, password, role, marital_status)
        if error:
            flash(error, "danger")
            return render_template(
                "auth/register.html",
                form_name=name,
                form_email=email,
                form_role=role,
                form_marital_status=marital_status,
                roles=User.VALID_ROLES,
                marital_statuses=User.VALID_MARITAL_STATUSES,
            ), 400

        login_session(user)
        flash(f"Welcome to Smart Life Planner, {user.name}! Your account is ready.", "success")
        return redirect(url_for("budget.dashboard"))

    return render_template(
        "auth/register.html",
        roles=User.VALID_ROLES,
        marital_statuses=User.VALID_MARITAL_STATUSES,
    )


@auth_bp.route("/login", methods=["GET", "POST"])
@auth_bp.route("/auth/login", methods=["GET", "POST"])
def login():
    if get_current_user():
        return redirect(url_for("budget.dashboard"))

    if request.method == "POST":
        email = request.form.get("email", "")
        password = request.form.get("password", "")
        user, error = authenticate_user(email, password)
        if error:
            flash(error, "danger")
            return render_template("auth/login.html", form_email=email), 401

        login_session(user)
        flash(f"Welcome back, {user.name}!", "success")
        next_url = request.args.get("next")
        if next_url and next_url.startswith("/"):
            return redirect(next_url)
        return redirect(url_for("budget.dashboard"))

    return render_template("auth/login.html")


@auth_bp.route("/auth/logout", methods=["POST", "GET"])
@auth_bp.route("/logout", methods=["POST", "GET"])
def logout():
    logout_session()
    flash("You have been logged out safely.", "info")
    return redirect(url_for("auth.login"))


@auth_bp.route("/auth/forgot-password", methods=["GET", "POST"])
@auth_bp.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    reset_link = None
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        raw_token, _user = create_password_reset_token(email)
        flash(
            "If an account exists for that email, a 30-minute single-use password reset link has been generated.",
            "info",
        )
        if raw_token:
            reset_link = url_for("auth.reset_password", token=raw_token, _external=False)
        return render_template(
            "auth/forgot_password.html",
            generated_reset_link=reset_link,
            submitted_email=email,
        )

    return render_template("auth/forgot_password.html", generated_reset_link=None)


@auth_bp.route("/auth/reset-password/<token>", methods=["GET", "POST"])
@auth_bp.route("/reset-password/<token>", methods=["GET", "POST"])
def reset_password(token: str):
    if request.method == "POST":
        new_password = request.form.get("new_password", "")
        confirm_password = request.form.get("confirm_password", "")
        if new_password != confirm_password:
            flash("New password and confirmation do not match.", "danger")
            return render_template("auth/reset_password.html", token=token), 400

        ok, message = reset_password_with_token(token, new_password)
        if not ok:
            flash(message, "danger")
            return render_template("auth/reset_password.html", token=token), 400

        logout_session()
        flash(message, "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/reset_password.html", token=token)


@auth_bp.route("/profile", methods=["GET", "POST"])
@auth_bp.route("/settings", methods=["GET", "POST"])
@login_required
def profile():
    user = get_current_user()
    if request.method == "POST":
        action = request.form.get("action", "update_profile")
        if action == "change_password":
            current_pw = request.form.get("current_password", "")
            new_pw = request.form.get("new_password", "")
            confirm_pw = request.form.get("confirm_password", "")
            if new_pw != confirm_pw:
                flash("New password and confirmation password do not match.", "danger")
            else:
                ok, msg = change_user_password(user, current_pw, new_pw)
                flash(msg, "success" if ok else "danger")
        else:
            name = request.form.get("name", user.name)
            role = request.form.get("role")
            marital_status = request.form.get("marital_status")
            ok, msg = update_user_profile(user, name, role, marital_status)
            flash(msg, "success" if ok else "danger")

        return redirect(url_for("auth.profile"))

    return render_template(
        "auth/profile.html",
        user=user,
        roles=User.VALID_ROLES,
        marital_statuses=User.VALID_MARITAL_STATUSES,
    )
