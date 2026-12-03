"""Explicit account maintenance: python -m scripts.manage_users --help."""

import argparse
import asyncio
import getpass
import os

from sqlalchemy import select

import app.models  # noqa: F401 -- register ORM tables and relationships
from app.core.config import settings
from app.core.security import get_password_hash
from app.database.session import AsyncSessionLocal
from app.models.users import User
from app.models.wallets import Wallet, WalletLedger
from app.schemas.auth import UserRegister


async def manage(args: argparse.Namespace) -> None:
    async with AsyncSessionLocal() as db:
        if args.command == "list":
            for user in (await db.scalars(select(User).order_by(User.email))).all():
                print(f"{user.email} admin={user.is_admin} active={user.is_active}")
            return

        email = args.email.strip().lower()
        user = await db.scalar(select(User).where(User.email == email))
        if args.command == "promote":
            if user is None:
                raise ValueError("Account not found; register it first")
            user.is_admin = True
        else:
            if settings.ENVIRONMENT != "development":
                raise ValueError("Demo accounts may only be created in development")
            if user is not None:
                raise ValueError("Account already exists")
            password = os.environ.get("DEMO_USER_PASSWORD") or getpass.getpass(
                "Demo account password: "
            )
            validated = UserRegister(
                email=email,
                password=password,
                full_name=args.name,
                terms_of_service=True,
                privacy_policy=True,
                risk_disclaimer=True,
            )
            user = User(
                email=validated.email,
                full_name=validated.full_name,
                hashed_password=get_password_hash(validated.password),
                is_verified=False,
            )
            db.add(user)
            await db.flush()
            balance = settings.DEFAULT_VIRTUAL_BALANCE_PAISE
            wallet = Wallet(user_id=user.id, balance_paise=balance, currency="INR")
            db.add(wallet)
            await db.flush()
            db.add(
                WalletLedger(
                    wallet_id=wallet.id,
                    amount_paise=balance,
                    balance_before_paise=0,
                    balance_after_paise=balance,
                    transaction_type="DEMO_CREDIT",
                    reference_id="DEVELOPMENT_ACCOUNT",
                )
            )
        await db.commit()
        print("Account operation completed. Credentials are never printed.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list", help="List accounts from the configured database")
    promote = commands.add_parser("promote", help="Grant admin access to an existing account")
    promote.add_argument("--email", required=True)
    demo = commands.add_parser("create-demo", help="Create an ordinary development account")
    demo.add_argument("--email", required=True)
    demo.add_argument("--name", default="Demo Trader")
    asyncio.run(manage(parser.parse_args()))


if __name__ == "__main__":
    main()
