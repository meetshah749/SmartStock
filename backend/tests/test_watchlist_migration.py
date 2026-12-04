"""Exercise real Alembic revisions only against a disposable SQLite file."""

import os
import sqlite3
import subprocess
import sys
from pathlib import Path


def test_watchlist_upgrade_preserves_existing_rows_and_can_round_trip(tmp_path):
    database = tmp_path / "migration.db"
    env = {
        **os.environ,
        "DATABASE_URL_SYNC": f"sqlite:///{database.as_posix()}",
        "DATABASE_URL": f"sqlite+aiosqlite:///{database.as_posix()}",
    }

    def migrate(*args):
        result = subprocess.run(
            [sys.executable, "-m", "alembic", *args],
            cwd=Path(__file__).resolve().parents[1],
            env=env,
            capture_output=True,
            text=True,
            timeout=60,
        )
        assert result.returncode == 0, result.stdout + result.stderr

    migrate("upgrade", "fd4253453fb4")
    with sqlite3.connect(database) as connection:
        # Independent sentinel proves this additive migration preserves other tables.
        connection.execute("CREATE TABLE acceptance_sentinel (value TEXT NOT NULL)")
        connection.execute("INSERT INTO acceptance_sentinel VALUES ('preserved')")
    migrate("upgrade", "head")
    with sqlite3.connect(database) as connection:
        tables = {
            row[0]
            for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")
        }
        assert {
            "instruments",
            "watchlists",
            "watchlist_items",
            "order_intents",
            "auth_rate_buckets",
        } <= tables
        assert {
            "statement_snapshots",
            "research_articles",
            "article_instruments",
            "saved_screens",
            "price_alerts",
            "notification_preferences",
            "notifications",
        } <= tables
        assert connection.execute("SELECT value FROM acceptance_sentinel").fetchone() == (
            "preserved",
        )
        foreign_keys = connection.execute("PRAGMA foreign_key_list(watchlist_items)").fetchall()
        assert {row[2] for row in foreign_keys} == {"instruments", "watchlists"}
        unique_indexes = connection.execute("PRAGMA index_list(instruments)").fetchall()
        assert any(row[2] for row in unique_indexes)
    migrate("downgrade", "fd4253453fb4")
    migrate("upgrade", "head")
    with sqlite3.connect(database) as connection:
        assert connection.execute("SELECT value FROM acceptance_sentinel").fetchone() == (
            "preserved",
        )

    # The preservation sentinel is intentionally outside ORM metadata. Remove only
    # this disposable test table after its checks, then compare application schema.
    with sqlite3.connect(database) as connection:
        connection.execute("DROP TABLE acceptance_sentinel")
    migrate("check")
