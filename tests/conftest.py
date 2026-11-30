"""
Pytest Configuration & Shared Fixtures (tests/conftest.py)
Creates an isolated in-memory SQLite database for each test function with
all 9 tables, 9 Pakistan household starter categories, and 12 Pakistan destinations seeded.
"""

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
PACKAGES_DIR = ROOT_DIR / ".packages"
for p in (PACKAGES_DIR, ROOT_DIR):
    if p.exists() and str(p) not in sys.path:
        sys.path.insert(0, str(p))

import pytest  # noqa: E402
from app import create_app  # noqa: E402
from app.extensions import db  # noqa: E402


@pytest.fixture()
def app():
    app = create_app("testing")
    yield app
    with app.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()
