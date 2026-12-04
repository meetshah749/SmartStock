"""Wallet application workflows; HTTP dependency wiring lives in api/v1."""

from typing import Any

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.users import User
from app.models.wallets import Wallet, WalletLedger
from app.schemas.trading import WalletLedgerOut
from app.services.trading_policy import reserved_cash


async def get_wallet_balance(current_user: User, db: AsyncSession) -> Any:
    stmt = select(Wallet).where(Wallet.user_id == current_user.id)
    res = await db.execute(stmt)
    wallet = res.scalar_one_or_none()

    if wallet is None:
        raise HTTPException(503, "Wallet unavailable; no substitute balance was used")
    balance_paise = wallet.balance_paise
    reserved = await reserved_cash(db, current_user.id)

    return {
        "user_id": current_user.id,
        "balance_paise": balance_paise,
        "balance_rupees": round(balance_paise / 100.0, 2),
        "currency": wallet.currency,
        "reserved_paise": reserved,
        "available_paise": balance_paise - reserved,
    }


async def get_wallet_ledger(current_user: User, db: AsyncSession) -> Any:
    wallet_res = await db.execute(select(Wallet).where(Wallet.user_id == current_user.id))
    wallet = wallet_res.scalar_one_or_none()

    if not wallet:
        raise HTTPException(503, "Wallet unavailable; ledger could not be loaded")

    stmt = (
        select(WalletLedger)
        .where(WalletLedger.wallet_id == wallet.id)
        .order_by(WalletLedger.created_at.desc())
    )
    res = await db.execute(stmt)
    entries = res.scalars().all()

    return [
        WalletLedgerOut(
            id=entry.id,
            amount_paise=entry.amount_paise,
            amount_rupees=round(entry.amount_paise / 100.0, 2),
            balance_before_paise=entry.balance_before_paise,
            balance_before_rupees=round(entry.balance_before_paise / 100.0, 2),
            balance_after_paise=entry.balance_after_paise,
            balance_after_rupees=round(entry.balance_after_paise / 100.0, 2),
            transaction_type=entry.transaction_type,
            reference_id=entry.reference_id,
            created_at=entry.created_at,
        )
        for entry in entries
    ]
