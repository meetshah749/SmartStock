"""One bounded authorized alert/delivery sweep; schedule externally if desired."""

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


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--user-id", required=True)
    parser.add_argument("--deliver-email", action="store_true")
    args = parser.parse_args()
    asyncio.run(run(args.user_id, args.deliver_email))
