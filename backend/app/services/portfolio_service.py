"""Portfolio application workflows; HTTP dependency wiring lives in api/v1."""

from typing import Any

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.simulation import HoldingIdentity
from app.models.trading import Holding, Portfolio
from app.models.users import User
from app.models.wallets import Wallet
from app.schemas.trading import HoldingOut, PortfolioSummaryOut
from app.services.market_data_service import get_market_provider
from app.services.trading_service import execution_price_paise

market_provider = get_market_provider()


async def valuation_quote(symbol):
    quote = await market_provider.get_stock_quote(symbol)
    if (
        not quote
        or quote.get("currency") != "INR"
        or quote.get("data_status") in {"STALE", "UNAVAILABLE"}
    ):
        raise HTTPException(
            503, f"Valuation unavailable for {symbol}; no substitute price was used"
        )
    return quote, execution_price_paise(quote)


async def get_portfolio_summary(current_user: User, db: AsyncSession) -> Any:
    wallet_res = await db.execute(select(Wallet).where(Wallet.user_id == current_user.id))
    wallet = wallet_res.scalar_one_or_none()
    if wallet is None:
        raise HTTPException(503, "Wallet unavailable; no substitute balance was used")
    wallet_balance = wallet.balance_paise / 100.0

    # 2. Fetch User Portfolio
    port_res = await db.execute(select(Portfolio).where(Portfolio.user_id == current_user.id))
    portfolio = port_res.scalar_one_or_none()

    if not portfolio:
        return PortfolioSummaryOut(
            total_invested_rupees=0.0,
            current_value_rupees=0.0,
            unrealized_pnl_rupees=0.0,
            unrealized_pnl_percent=0.0,
            realized_pnl_rupees=0.0,
            wallet_balance_rupees=wallet_balance,
            holdings_count=0,
        )

    # 3. Calculate live market values for holdings
    hold_res = await db.execute(select(Holding).where(Holding.portfolio_id == portfolio.id))
    holdings = hold_res.scalars().all()

    total_invested_paise = 0
    current_value_paise = 0
    statuses = set()

    for h in holdings:
        total_invested_paise += h.total_invested_paise
        quote, price_paise = await valuation_quote(h.symbol)
        current_value_paise += price_paise * h.quantity
        statuses.add(quote.get("data_status", "UNKNOWN"))

    total_invested = total_invested_paise / 100.0
    current_val = current_value_paise / 100.0
    unrealized_pnl = (current_value_paise - total_invested_paise) / 100.0
    unrealized_pnl_pct = (unrealized_pnl / total_invested * 100.0) if total_invested > 0 else 0.0
    realized_pnl = portfolio.realized_pnl_paise / 100.0

    return PortfolioSummaryOut(
        total_invested_rupees=round(total_invested, 2),
        current_value_rupees=round(current_val, 2),
        unrealized_pnl_rupees=round(unrealized_pnl, 2),
        unrealized_pnl_percent=round(unrealized_pnl_pct, 2),
        realized_pnl_rupees=round(realized_pnl, 2),
        wallet_balance_rupees=round(wallet_balance, 2),
        holdings_count=len(holdings),
        valuation_status=", ".join(sorted(statuses)) if statuses else "NO_HOLDINGS",
    )


async def get_portfolio_holdings(current_user: User, db: AsyncSession) -> Any:
    port_res = await db.execute(select(Portfolio).where(Portfolio.user_id == current_user.id))
    portfolio = port_res.scalar_one_or_none()

    if not portfolio:
        return []

    hold_res = await db.execute(select(Holding).where(Holding.portfolio_id == portfolio.id))
    holdings = hold_res.scalars().all()

    results = []
    for h in holdings:
        quote, price_paise = await valuation_quote(h.symbol)
        identity = await db.scalar(
            select(HoldingIdentity).where(HoldingIdentity.holding_id == h.id)
        )
        curr_price = price_paise / 100.0
        curr_val = price_paise * h.quantity / 100.0
        total_inv = h.total_invested_paise / 100.0
        unrealized = (price_paise * h.quantity - h.total_invested_paise) / 100.0
        unrealized_pct = (unrealized / total_inv * 100.0) if total_inv > 0 else 0.0

        results.append(
            HoldingOut(
                id=h.id,
                symbol=h.symbol,
                company_name=h.company_name,
                quantity=h.quantity,
                avg_buy_price_paise=h.avg_buy_price_paise,
                avg_buy_price_rupees=h.avg_buy_price_paise / 100.0,
                total_invested_paise=h.total_invested_paise,
                total_invested_rupees=total_inv,
                current_price_rupees=round(curr_price, 2),
                current_value_rupees=round(curr_val, 2),
                unrealized_pnl_rupees=round(unrealized, 2),
                unrealized_pnl_percent=round(unrealized_pct, 2),
                source=quote.get("source"),
                data_status=quote.get("data_status", "UNKNOWN"),
                quote_timestamp=quote.get("timestamp"),
                instrument_id=identity.instrument_id if identity else None,
                identity_status="CANONICAL" if identity else "LEGACY_UNRESOLVED",
            )
        )

    return results
