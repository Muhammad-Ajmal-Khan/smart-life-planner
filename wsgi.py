"""
PythonAnywhere & Production WSGI Entry Point (wsgi.py)
In PythonAnywhere Web Tab -> WSGI Configuration File:
Point sys.path to this project folder and import `application` from `wsgi`.
"""

import os
import sys
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent
PACKAGES_DIR = PROJECT_DIR / ".packages"
for p in (PACKAGES_DIR, PROJECT_DIR):
    if p.exists() and str(p) not in sys.path:
        sys.path.insert(0, str(p))

from app import create_app  # noqa: E402

application = create_app(os.environ.get("FLASK_ENV", "production"))
