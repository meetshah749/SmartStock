"""Bounded authorized alert/delivery sweeps; optional explicit long-running watch."""

import argparse
import asyncio

from sqlalchemy import select

from app.database.session import AsyncSessionLocal
from app.models.users import User
from app.services.alert_service import deliver, evaluate_alerts
from app.services.market_data_service import close_market_provider


async def run(user_id, email):
    try:
        async with AsyncSessionLocal() as db:
            user = await db.scalar(select(User).where(User.id == user_id, User.is_active == True))
            if user is None:
                raise ValueError("Active application user not found")
            result = await evaluate_alerts(db, user)
            print(
                {
                    "evaluated": result["evaluated"],
                    "triggered": len(result["triggered"]),
                    "unavailable": len(result["unavailable"]),
                }
            )
            if email:
                print(await deliver(db, user))
    finally:
        await close_market_provider()


async def watch(user_id, email, interval):
    while True:
        await run(user_id, email)
        await asyncio.sleep(interval)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--user-id", required=True)
    parser.add_argument("--deliver-email", action="store_true")
    parser.add_argument(
        "--watch", action="store_true", help="Continue bounded sweeps until interrupted"
    )
    parser.add_argument("--interval-seconds", type=int, default=60)
    args = parser.parse_args()
    if not 30 <= args.interval_seconds <= 3600:
        parser.error("Watch interval must be between 30 and 3600 seconds")
    try:
        asyncio.run(
            watch(args.user_id, args.deliver_email, args.interval_seconds)
            if args.watch
            else run(args.user_id, args.deliver_email)
        )
    except KeyboardInterrupt:
        pass
