"""Local cross-process request budget. Separate from all user application databases."""

import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

from app.core.config import ROOT_DIR


def take_budget(provider, maximum=20, *, path=None):
    path = (
        Path(path) if path else ROOT_DIR / "research-artifacts" / "provider-request-budget.sqlite"
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    day = datetime.now(timezone.utc).date().isoformat()
    with closing(sqlite3.connect(path, timeout=10)) as db, db:
        db.execute(
            "CREATE TABLE IF NOT EXISTS request_budget (provider TEXT,day TEXT,used INTEGER,PRIMARY KEY(provider,day))"
        )
        db.execute("BEGIN IMMEDIATE")
        row = db.execute(
            "SELECT used FROM request_budget WHERE provider=? AND day=?", (provider, day)
        ).fetchone()
        if row and row[0] >= maximum:
            return False
        db.execute(
            "INSERT INTO request_budget VALUES (?,?,1) ON CONFLICT(provider,day) DO UPDATE SET used=used+1",
            (provider, day),
        )
    return True
