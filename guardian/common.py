"""Shared storage and authentication primitives. No credentials in source."""

import hashlib
import json
import os
import secrets
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from fastapi import Header, HTTPException

ROOT = Path(__file__).resolve().parent.parent
DATA = Path(os.environ.get("PG_DATA_DIR", ROOT / "runtime"))
BASE = int(os.environ.get("PG_BASE_PORT", "8000"))
INVENTORY = os.environ.get("PG_INVENTORY_URL", f"http://127.0.0.1:{BASE + 1}")
DEMAND = os.environ.get("PG_DEMAND_URL", f"http://127.0.0.1:{BASE + 2}")
NOTIFY = os.environ.get("PG_NOTIFY_URL", f"http://127.0.0.1:{BASE + 3}")


def now():
    return datetime.now(timezone.utc).isoformat()


def uid(prefix):
    return prefix + "-" + secrets.token_hex(8)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


@contextmanager
def db(name, write=False):
    DATA.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DATA / f"{name}.db", timeout=10)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys=ON")
    try:
        if write:
            connection.execute("BEGIN IMMEDIATE")
        else:
            connection.execute("BEGIN")
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def auth(role, authorization):
    expected = os.environ.get(f"PG_{role.upper()}_TOKEN", "")
    supplied = (authorization or "").removeprefix("Bearer ")
    if not expected or not secrets.compare_digest(expected, supplied):
        raise HTTPException(403, f"{role} credential required")


def agent_auth(authorization: str | None = Header(None)):
    auth("agent", authorization)


def reviewer_auth(authorization: str | None = Header(None)):
    auth("reviewer", authorization)


def event(c, kind, subject, payload):
    c.execute(
        "INSERT INTO audit VALUES(?,?,?,?,?)",
        (uid("evt"), now(), kind, subject, canonical(payload)),
    )


def rows(c, sql, params=()):
    return [dict(r) for r in c.execute(sql, params)]


def metadata(c):
    return dict(c.execute("SELECT key,value FROM meta").fetchall())


def evidence_write_lock(fn):
    """Serialize cross-service evidence mutation and approval on this local host.

    Inventory approval holds this lock while re-reading demand and committing.
    CSV import cannot change demand in the revalidation-to-commit interval.
    This is deliberately local-host coordination, not a distributed lock.
    """
    import fcntl
    from functools import wraps

    @wraps(fn)
    def wrapped(*args, **kwargs):
        DATA.mkdir(parents=True, exist_ok=True)
        with (DATA / "evidence.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            try:
                return fn(*args, **kwargs)
            finally:
                fcntl.flock(lock, fcntl.LOCK_UN)

    return wrapped
