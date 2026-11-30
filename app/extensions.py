"""
Database & Extensions Initialization (app/extensions.py)
Configures SQLAlchemy and enforces SQLite foreign key constraints (ON DELETE SET NULL / CASCADE / RESTRICT).
"""

import sys
import types
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

# On MSYS2 MinGW Python builds where Windows Application Control blocks _overlapped.pyd
# (used only by asyncio's Windows ProactorEventLoop, which synchronous Flask + SQLite never uses),
# provide a lightweight fallback module so SQLAlchemy's top-level `import asyncio` succeeds cleanly.
try:
    import _overlapped  # noqa: F401
except ImportError:
    _stub = types.ModuleType("_overlapped")
    _stub.INVALID_HANDLE_VALUE = -1
    _stub.Overlapped = object
    _stub.BindLocal = lambda *a, **kw: None
    _stub.FormatMessage = lambda *a, **kw: ""
    _stub.RegisterWaitWithQueue = lambda *a, **kw: None
    _stub.UnregisterWait = lambda *a, **kw: None
    _stub.UnregisterWaitEx = lambda *a, **kw: None
    _stub.CreateIoCompletionPort = lambda *a, **kw: None
    _stub.GetQueuedCompletionStatus = lambda *a, **kw: None
    _stub.PostQueuedCompletionStatus = lambda *a, **kw: None
    _stub.WSAConnect = lambda *a, **kw: None
    sys.modules["_overlapped"] = _stub

try:
    import PIL  # noqa: F401
except ImportError:
    _pil_mod = types.ModuleType("PIL")
    _pil_img = types.ModuleType("PIL.Image")
    _pil_img.Image = object
    _pil_img.open = lambda *a, **kw: None
    _pil_mod.Image = _pil_img
    sys.modules["PIL"] = _pil_mod
    sys.modules["PIL.Image"] = _pil_img

from flask_sqlalchemy import SQLAlchemy  # noqa: E402
from sqlalchemy import event  # noqa: E402
from sqlalchemy.engine import Engine  # noqa: E402

db = SQLAlchemy()


@event.listens_for(Engine, "connect")
def _set_sqlite_pragma(dbapi_connection, _connection_record):
    """Ensure SQLite enforces foreign key constraints (CASCADE, SET NULL, RESTRICT)."""
    cursor = dbapi_connection.cursor()
    try:
        cursor.execute("PRAGMA foreign_keys=ON")
    finally:
        cursor.close()


def to_decimal(value, default="0.00") -> Decimal:
    """Convert any numeric or string input to an exact 2-decimal PKR Decimal."""
    if value is None or value == "":
        return Decimal(default).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    try:
        cleaned = str(value).replace(",", "").strip()
        return Decimal(cleaned).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError(f"Invalid monetary amount: {value}")


def format_pkr(amount) -> str:
    """Format a numeric or Decimal value cleanly as 'PKR 1,234.56'."""
    dec = to_decimal(amount)
    return f"PKR {dec:,.2f}"
