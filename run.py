"""
Local Development Entry Point (run.py)
Usage: python run.py
"""

import sys
from pathlib import Path

PACKAGES_DIR = Path(__file__).resolve().parent / ".packages"
if PACKAGES_DIR.exists() and str(PACKAGES_DIR) not in sys.path:
    sys.path.insert(0, str(PACKAGES_DIR))

from app import create_app  # noqa: E402

app = create_app("development")

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
