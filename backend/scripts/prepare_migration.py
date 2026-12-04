"""Read-only source backup and isolated legacy adoption rehearsal. Never migrates source."""

import hashlib
import json
import os
import sqlite3
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy.engine import make_url

from app.core.config import settings


def fingerprints(connection):
    tables = [
        row[0]
        for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' AND name!='alembic_version'"
        )
    ]
    result = {}
    for table in tables:
        quoted = '"' + table.replace('"', '""') + '"'
        rows = connection.execute("SELECT * FROM " + quoted).fetchall()
        digest = hashlib.sha256(
            json.dumps(sorted([json.dumps(row, default=str) for row in rows])).encode()
        ).hexdigest()
        result[table] = {"rows": len(rows), "sha256": digest}
    return result


def main():
    url = make_url(settings.DATABASE_URL_SYNC)
    if url.get_backend_name() != "sqlite":
        raise SystemExit(
            "This preparation command supports local SQLite only; use reviewed pg_dump for PostgreSQL."
        )
    source = Path(url.database).resolve()
    if not source.is_file():
        raise SystemExit("Configured local source does not exist; no database created.")
    destination = (
        Path(__file__).resolve().parents[2]
        / "research-artifacts"
        / "backups"
        / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    )
    destination.mkdir(parents=True, exist_ok=False)
    backup = destination / "pre-migration.sqlite"
    clone = destination / "rehearsal.sqlite"
    with sqlite3.connect(source.as_uri() + "?mode=ro", uri=True) as origin:
        before = fingerprints(origin)
        managed = bool(
            origin.execute("SELECT name FROM sqlite_master WHERE name='alembic_version'").fetchone()
        )
        with sqlite3.connect(backup) as target:
            origin.backup(target)
        with sqlite3.connect(clone) as target:
            origin.backup(target)
    env = {
        **os.environ,
        "DEBUG": "false",
        "SMTP_HOST": "",
        "AI_API_KEY": "",
        "FINBERT_MODEL_PATH": "",
        "DATABASE_URL": "sqlite+aiosqlite:///" + clone.as_posix(),
        "DATABASE_URL_SYNC": "sqlite:///" + clone.as_posix(),
    }
    backend = Path(__file__).resolve().parents[1]
    if not managed:
        command = "import asyncio; import app.models; from app.database.schema import ensure_db_schema; asyncio.run(ensure_db_schema())"
        result = subprocess.run(
            [sys.executable, "-c", command], cwd=backend, env=env, capture_output=True, text=True
        )
        if result.returncode:
            raise SystemExit("Isolated additive compatibility rehearsal failed. Source untouched.")
        # Stamping is a diagnostic on the disposable clone ONLY, after compatibility.
        result = subprocess.run(
            [sys.executable, "-m", "alembic", "stamp", "head"],
            cwd=backend,
            env=env,
            capture_output=True,
            text=True,
        )
    else:
        result = subprocess.run(
            [sys.executable, "-m", "alembic", "upgrade", "head"],
            cwd=backend,
            env=env,
            capture_output=True,
            text=True,
        )
    check = subprocess.run(
        [sys.executable, "-m", "alembic", "check"],
        cwd=backend,
        env=env,
        capture_output=True,
        text=True,
    )
    with sqlite3.connect(clone) as connection:
        integrity = connection.execute("PRAGMA integrity_check").fetchone()[0]
        after = fingerprints(connection)
    preserved = all(after.get(table) == value for table, value in before.items())
    manifest = {
        "source_modified": False,
        "source_name": source.name,
        "managed_source": managed,
        "backup": str(backup),
        "backup_sha256": hashlib.sha256(backup.read_bytes()).hexdigest(),
        "rehearsal": str(clone),
        "legacy_table_preservation": preserved,
        "integrity": integrity,
        "migration_exit": result.returncode,
        "schema_check_exit": check.returncode,
        "original_tables": before,
        "schema_check": (check.stdout + check.stderr)[-10000:],
        "approval_required": "Do not modify existing development DB until the user approves the concrete adoption/migration plan.",
    }
    (destination / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(
        json.dumps(
            {
                key: manifest[key]
                for key in [
                    "source_modified",
                    "managed_source",
                    "legacy_table_preservation",
                    "integrity",
                    "migration_exit",
                    "schema_check_exit",
                    "backup",
                ]
            },
            indent=2,
        )
    )
    print("Review private manifest; source database was opened read-only.")


if __name__ == "__main__":
    main()
