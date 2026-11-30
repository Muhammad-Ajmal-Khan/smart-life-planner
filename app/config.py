"""
Application Configuration Module (app/config.py)
Supports Development, Testing, and Production (PythonAnywhere) environments.
"""

import os
from datetime import timedelta
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


class Config:
    """Base configuration shared across all environments."""

    APP_NAME = "Smart Life Planner"
    CURRENCY = "PKR"
    SECRET_KEY = os.environ.get(
        "SECRET_KEY",
        "smart-life-planner-dev-secret-key-2026-pk-secure",
    )

    # Default SQLite database path inside workspace root
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL",
        f"sqlite:///{BASE_DIR / 'smart_life_planner.db'}",
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Session & Cookie Security (HttpOnly rotating session cookies, 14-day lifetime)
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = (
        os.environ.get("SESSION_COOKIE_SECURE", "False").lower() == "true"
    )
    PERMANENT_SESSION_LIFETIME = timedelta(days=14)

    # Pagination & Throttling defaults
    EXPENSES_PER_PAGE = 15
    PASSWORD_RESET_EXPIRY_MINUTES = 30


class DevelopmentConfig(Config):
    DEBUG = True


class TestingConfig(Config):
    TESTING = True
    DEBUG = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SESSION_COOKIE_SECURE = False


class ProductionConfig(Config):
    DEBUG = False
    SESSION_COOKIE_SECURE = True


CONFIG_MAP = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}
