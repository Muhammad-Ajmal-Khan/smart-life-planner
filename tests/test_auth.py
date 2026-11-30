"""
Authentication, Password Recovery, Profile & Security Tests (tests/test_auth.py)
Verifies Acceptance Criteria #01, #02, #03, and #15.
"""

from app.models.user import User


def test_public_homepage_and_health(client):
    res = client.get("/")
    assert res.status_code == 200
    assert b"SMART LIFE PLANNER" in res.data

    health = client.get("/api/v1/health")
    assert health.status_code == 200
    assert health.get_json()["status"] == "ok"


def test_registration_login_logout_and_protected_routes(client, app):
    # Unauthenticated request to /dashboard redirects to /auth/login
    unauth = client.get("/dashboard")
    assert unauth.status_code == 302
    assert "/auth/login" in unauth.headers["Location"]

    # Register new account (3-field + optional profile attributes)
    reg_res = client.post(
        "/auth/register",
        data={
            "name": "Ajmal Khan",
            "email": "Ajmal@Example.com",
            "password": "StrongPassword123!",
            "role": "Student",
            "marital_status": "Single",
        },
        follow_redirects=True,
    )
    assert reg_res.status_code == 200
    assert b"Ajmal Khan" in reg_res.data

    # Verify email normalized to lowercase and password_hash never exposed in safe dict
    with app.app_context():
        user = User.query.filter_by(email="ajmal@example.com").first()
        assert user is not None
        assert user.role == "Student"
        assert user.marital_status == "Single"
        assert "password_hash" not in user.to_safe_dict()

    # Duplicate email registration is rejected
    client.post("/auth/logout")
    dup_res = client.post(
        "/auth/register",
        data={
            "name": "Duplicate User",
            "email": "ajmal@example.com",
            "password": "AnotherPassword123!",
        },
    )
    assert dup_res.status_code == 400
    assert b"already registered" in dup_res.data

    # Invalid login attempt returns 401
    bad_login = client.post(
        "/auth/login",
        data={"email": "ajmal@example.com", "password": "WrongPassword"},
    )
    assert bad_login.status_code == 401

    # Valid login succeeds
    good_login = client.post(
        "/auth/login",
        data={"email": "AJMAL@example.com", "password": "StrongPassword123!"},
        follow_redirects=True,
    )
    assert good_login.status_code == 200
    assert b"Financial Dashboard" in good_login.data


def test_forgot_reset_password_single_use_token_and_change_password(client, app):
    from app.services.auth_service import create_password_reset_token

    client.post(
        "/auth/register",
        data={
            "name": "Ayesha Tariq",
            "email": "ayesha@example.com",
            "password": "InitialPassword123",
        },
    )
    client.post("/auth/logout")

    with app.app_context():
        raw_token, user = create_password_reset_token("ayesha@example.com")
        assert raw_token is not None
        assert user is not None

    # Use single-use reset token to set new password
    reset_res = client.post(
        f"/auth/reset-password/{raw_token}",
        data={
            "new_password": "UpdatedPassword456!",
            "confirm_password": "UpdatedPassword456!",
        },
        follow_redirects=True,
    )
    assert reset_res.status_code == 200
    assert b"reset successfully" in reset_res.data

    # Re-using the same token a second time MUST fail (single-use enforcement)
    reuse_res = client.post(
        f"/auth/reset-password/{raw_token}",
        data={
            "new_password": "ThirdPassword789!",
            "confirm_password": "ThirdPassword789!",
        },
    )
    assert reuse_res.status_code == 400
    assert b"invalid or has expired" in reuse_res.data

    # Login with new password and test Profile & Change Password
    login_res = client.post(
        "/auth/login",
        data={"email": "ayesha@example.com", "password": "UpdatedPassword456!"},
    )
    assert login_res.status_code == 302

    profile_res = client.post(
        "/profile",
        data={
            "action": "update_profile",
            "name": "Ayesha Tariq Khan",
            "role": "Salaried",
            "marital_status": "Married",
        },
        follow_redirects=True,
    )
    assert profile_res.status_code == 200
    assert b"Ayesha Tariq Khan" in profile_res.data

    pw_change = client.post(
        "/profile",
        data={
            "action": "change_password",
            "current_password": "UpdatedPassword456!",
            "new_password": "FinalPassword999!",
            "confirm_password": "FinalPassword999!",
        },
        follow_redirects=True,
    )
    assert pw_change.status_code == 200
    assert b"Password updated successfully" in pw_change.data
