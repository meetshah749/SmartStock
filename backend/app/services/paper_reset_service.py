import hashlib
from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy import delete, func, select, update

from app.models.documents import SavedDocument
from app.models.simulation import EquitySnapshot, HoldingIdentity, LimitIntent
from app.models.trading import Holding, Portfolio
from app.models.wallets import WalletLedger
from app.services.trading_service import lock_wallet


async def reset(db, user, payload):
    wallet = await lock_wallet(db, user.id)
    digest = hashlib.sha256(("paper-reset:" + payload.client_key).encode()).hexdigest()
    previous = await db.scalar(
        select(SavedDocument).where(
            SavedDocument.user_id == user.id,
            SavedDocument.kind == "report",
            SavedDocument.digest == digest,
        )
    )
    if previous:
        return {
            "archive_id": previous.id,
            "status": "RESET_RECORDED",
            "notice": "Original reset receipt; this retry did not reset the account again.",
        }
    if (
        await db.scalar(
            select(func.count())
            .select_from(SavedDocument)
            .where(SavedDocument.user_id == user.id, SavedDocument.kind == "report")
        )
        >= 100
    ):
        raise HTTPException(409, "Remove unused reports before creating a reset archive")
    if (
        await db.scalar(
            select(func.count())
            .select_from(EquitySnapshot)
            .where(EquitySnapshot.user_id == user.id)
        )
        >= 1000
    ):
        raise HTTPException(
            409, "Equity observation storage limit reached; reset cannot discard old observations"
        )
    portfolio = await db.scalar(select(Portfolio).where(Portfolio.user_id == user.id))
    holdings = (
        (await db.scalars(select(Holding).where(Holding.portfolio_id == portfolio.id))).all()
        if portfolio
        else []
    )
    intents = (
        await db.scalars(
            select(LimitIntent).where(
                LimitIntent.user_id == user.id, LimitIntent.status == "PENDING"
            )
        )
    ).all()
    stamp = datetime.now(timezone.utc).isoformat()
    archive = SavedDocument(
        user_id=user.id,
        kind="report",
        name="Virtual account reset archive",
        digest=digest,
        data={
            "schema_version": 1,
            "kind": "simulation_reset",
            "captured_at": stamp,
            "sources": [],
            "user_notes": "Explicit user-confirmed virtual-account reset.",
            "data": {
                "cash_paise": wallet.balance_paise,
                "positions": [
                    {
                        "symbol": row.symbol,
                        "quantity": row.quantity,
                        "cost_basis_paise": row.total_invested_paise,
                        "average_buy_paise": row.avg_buy_price_paise,
                    }
                    for row in holdings
                ],
                "portfolio_cost_basis_paise": portfolio.total_invested_paise if portfolio else 0,
                "realized_pnl_paise": portfolio.realized_pnl_paise if portfolio else 0,
                "cancelled_pending_intents": [
                    {
                        "id": row.id,
                        "symbol": row.symbol,
                        "side": row.side,
                        "quantity": row.quantity,
                        "reserved_paise": row.reserved_paise,
                    }
                    for row in intents
                ],
                "new_cash_paise": 50000,
            },
            "notice": "Archived book values, not market valuations. Active positions were cleared by explicit confirmation; historical orders, trades and ledger remain. New virtual-account performance epoch starts with INR 500.",
        },
    )
    db.add(archive)
    await db.flush()
    if portfolio:
        await db.execute(
            delete(HoldingIdentity).where(HoldingIdentity.portfolio_id == portfolio.id)
        )
        await db.execute(delete(Holding).where(Holding.portfolio_id == portfolio.id))
        portfolio.total_invested_paise = 0
        portfolio.realized_pnl_paise = 0
    await db.execute(
        update(LimitIntent)
        .where(LimitIntent.user_id == user.id, LimitIntent.status == "PENDING")
        .values(status="CANCELLED")
    )
    before = wallet.balance_paise
    wallet.balance_paise = 50000
    db.add(
        WalletLedger(
            wallet_id=wallet.id,
            amount_paise=50000 - before,
            balance_before_paise=before,
            balance_after_paise=50000,
            transaction_type="SIMULATION_RESET",
            reference_id=archive.id,
        )
    )
    await db.flush()
    db.add(
        EquitySnapshot(
            user_id=user.id,
            data={
                "cash_paise": 50000,
                "reserved_paise": 0,
                "positions": [],
                "holdings_value_paise": 0,
                "equity_paise": 50000,
                "cost_basis_paise": 0,
                "realized_pnl_paise": 0,
                "reset_epoch": archive.id,
                "methodology": "Explicitly reset virtual-account opening observation; historical data retained in the owned reset archive.",
            },
        )
    )
    await db.commit()
    return {
        "archive_id": archive.id,
        "status": "RESET_RECORDED",
        "notice": "Active paper account reset to INR 500. Previous book values are saved in Reports; historical orders and ledger were preserved.",
    }
