"""Opt-in local scheduler. Default prints the plan; never installs or enables SMTP."""

import argparse
import asyncio
import json
import sqlite3
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

JOBS = {
    "market_ingestion": 300,
    "news_sync": 28800,
    "alert_evaluation": 60,
    "model_evaluation": 86400,
}


class ExecutionStore:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connection() as db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS executions (job TEXT, slot INTEGER, status TEXT, lease_until REAL, attempts INTEGER, updated_at TEXT, detail TEXT, PRIMARY KEY(job,slot))"
            )

    @contextmanager
    def connection(self):
        connection = sqlite3.connect(self.path, timeout=10)
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def claim(self, job, slot, now=None):
        now = time.time() if now is None else now
        with self.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute(
                "SELECT status,lease_until,attempts FROM executions WHERE job=? AND slot=?",
                (job, slot),
            ).fetchone()
            if row and (row[0] == "SUCCEEDED" or row[1] > now or row[2] >= 3):
                return False
            db.execute(
                "INSERT INTO executions VALUES (?,?, 'RUNNING',?,1,?,'') ON CONFLICT(job,slot) DO UPDATE SET status='RUNNING',lease_until=excluded.lease_until,attempts=executions.attempts+1,updated_at=excluded.updated_at",
                (job, slot, now + 300, datetime.now(timezone.utc).isoformat()),
            )
            return True

    def finish(self, job, slot, status, detail):
        with self.connection() as db:
            db.execute(
                "UPDATE executions SET status=?,lease_until=0,updated_at=?,detail=? WHERE job=? AND slot=?",
                (status, datetime.now(timezone.utc).isoformat(), detail[:1000], job, slot),
            )


async def perform(job, config):
    from app.core.config import settings

    if settings.ENVIRONMENT == "production" or settings.MARKET_DATA_USAGE != "private":
        raise ValueError("Scheduler is for private local operation")
    if job == "model_evaluation":
        # The offline command creates candidate evidence only, never promotion.
        dataset = config.get("model_dataset")
        if not dataset:
            return {"status": "UNCONFIGURED", "reason": "No verified authorized adjusted dataset"}
        import sys

        output = (
            Path(config["artifact_directory"]) / "candidate-evaluations" / str(int(time.time()))
        )
        source = json.loads(Path(dataset).read_text(encoding="utf-8"))
        if (
            source.get("is_fixture") is not False
            or source.get("training_rights_confirmed") is not True
        ):
            raise ValueError("Scheduled real evaluation requires authorized nonfixture data")
        process = await asyncio.create_subprocess_exec(
            sys.executable,
            "-m",
            "smartstock_ml.predictions",
            str(Path(dataset).resolve()),
            str(output.resolve()),
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.DEVNULL,
        )
        try:
            await asyncio.wait_for(process.wait(), 240)
        except BaseException:
            process.kill()
            await process.wait()
            raise
        if process.returncode:
            raise ValueError("Offline evaluation did not pass validation")
        return {"status": "CANDIDATE_EVALUATED", "promoted": False}
    from app.services.market_data_service import get_market_provider

    if job == "market_ingestion":
        provider = get_market_provider()
        rows = []
        for symbol in config["symbols"]:
            try:
                quote = await provider.get_stock_quote(symbol)
                rows.append(
                    {
                        "symbol": symbol,
                        "quote": quote,
                        "status": (quote or {}).get("data_status", "UNAVAILABLE"),
                    }
                )
            except Exception:
                rows.append({"symbol": symbol, "quote": None, "status": "UNAVAILABLE"})
        path = Path(config["artifact_directory"]) / "market-cache.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(".pending.json")
        temporary.write_text(
            json.dumps(
                {"captured_at": datetime.now(timezone.utc).isoformat(), "observations": rows},
                default=str,
            ),
            encoding="utf-8",
        )
        temporary.replace(path)
        return {"status": "RECORDED", "available": sum(row["quote"] is not None for row in rows)}
    from sqlalchemy import select

    from app.database.session import AsyncSessionLocal
    from app.models.users import User

    async with AsyncSessionLocal() as db:
        user = await db.scalar(
            select(User).where(User.id == config["user_id"], User.is_active == True)
        )
        if user is None:
            raise ValueError("Configured owner must be an existing active user")
        if job == "news_sync":
            from app.integrations.marketaux import synchronize

            return {
                "results": [await synchronize(db, user, symbol) for symbol in config["symbols"]]
            }
        from app.services.alert_service import evaluate_alerts

        result = await evaluate_alerts(db, user)
        return {
            "evaluated": result["evaluated"],
            "triggered": len(result["triggered"]),
            "unavailable": len(result["unavailable"]),
            "email_delivery": False,
        }


async def sweep(config, store, action=perform):
    for job, interval in JOBS.items():
        if job not in config.get("jobs", list(JOBS)):
            continue
        slot = int(time.time()) // interval
        for attempt in range(3):
            if not store.claim(job, slot):
                break
            try:
                result = await asyncio.wait_for(action(job, config), timeout=260)
                store.finish(job, slot, "SUCCEEDED", json.dumps(result, default=str))
                print(json.dumps({"job": job, "status": "SUCCEEDED", "result": result}), flush=True)
                break
            except asyncio.CancelledError:
                store.finish(job, slot, "INTERRUPTED", "Cancelled; bounded retry permitted")
                raise
            except Exception as error:
                # Never log exception bodies/HTTP URLs/SQL parameters or secrets.
                store.finish(job, slot, "FAILED", type(error).__name__)
                print(
                    json.dumps(
                        {"job": job, "status": "FAILED", "error_type": type(error).__name__}
                    ),
                    flush=True,
                )
                if attempt < 2:
                    await asyncio.sleep(2**attempt)


async def run(config, once):
    from app.services.market_data_service import close_market_provider

    store = ExecutionStore(Path(config["artifact_directory"]) / "scheduler-state.sqlite")
    try:
        while True:
            await sweep(config, store)
            if once:
                break
            await asyncio.sleep(15)
    finally:
        await close_market_provider()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument(
        "--execute",
        action="store_true",
        help="Execute against configured application database only after migration approval",
    )
    parser.add_argument("--once", action="store_true")
    args = parser.parse_args()
    config = json.loads(args.config.read_text(encoding="utf-8"))
    if (
        not config.get("user_id")
        or not 1 <= len(config.get("symbols", [])) <= 6
        or not config.get("artifact_directory")
    ):
        parser.error("Configuration needs owner UUID,1–6 symbols and local artifact_directory")
    unknown = set(config.get("jobs", JOBS)) - set(JOBS)
    if unknown:
        parser.error("Unknown scheduler job")
    if not args.execute:
        print(
            json.dumps(
                {
                    "status": "PLAN_ONLY",
                    "jobs": JOBS,
                    "email_delivery": False,
                    "notice": "No application database opened or modified. Review migration/backup plan before --execute.",
                },
                indent=2,
            )
        )
        return
    try:
        asyncio.run(run(config, args.once))
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
