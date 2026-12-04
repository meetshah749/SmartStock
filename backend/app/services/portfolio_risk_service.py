import asyncio
import math
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import func, select

from app.models.trading import Holding, Portfolio
from app.services.market_data_service import get_market_provider
from app.services.portfolio_service import get_portfolio_holdings
from app.services.research_service import resolve_instrument
from app.services.wallet_service import get_wallet_balance
from smartstock_ml.risk import scenario


def adjusted_series(rows, source=None):
    if not rows or any(
        row.get("adjustment_status") != "PROVIDER_AUTO_ADJUSTED"
        or row.get("bar_interval") != "1d"
        or row.get("data_status") in {"DEVELOPMENT DATA", "FIXTURE", "UNAVAILABLE", "STALE"}
        for row in rows
    ):
        raise ValueError(
            "Risk requires explicitly adjusted historical daily bars; unknown corporate actions cannot be substituted"
        )
    if len({row.get("source") for row in rows}) != 1 or not rows[0].get("source"):
        raise ValueError("Risk histories cannot mix or omit source identity")
    if source is not None and rows[0].get("source") != source:
        raise ValueError("History source differs from the selected provider")
    result = {}
    today = datetime.now(timezone(timedelta(hours=5, minutes=30))).date().isoformat()
    for row in rows:
        stamp = datetime.fromisoformat(str(row["timestamp"]).replace("Z", "+00:00"))
        if (
            stamp.tzinfo is None
            or not math.isfinite(float(row["close"]))
            or float(row["close"]) <= 0
        ):
            raise ValueError("Invalid adjusted history")
        day = stamp.astimezone(timezone(timedelta(hours=5, minutes=30))).date().isoformat()
        if day >= today:
            continue
        if day in result:
            raise ValueError("Duplicate daily session in risk history")
        result[day] = float(row["close"])
    return result


async def risk(db, user):
    wallet = await get_wallet_balance(user, db)
    count = await db.scalar(
        select(func.count())
        .select_from(Holding)
        .join(Portfolio, Holding.portfolio_id == Portfolio.id)
        .where(Portfolio.user_id == user.id)
    )
    if count > 20:
        return {
            "status": "UNAVAILABLE",
            "metrics": None,
            "allocations": [],
            "cash_rupees": wallet["balance_rupees"],
            "notice": "This bounded personal-research calculation supports up to 20 holdings. No partial-universe risk is shown.",
        }
    holdings = await get_portfolio_holdings(user, db)
    if not holdings:
        return {
            "status": "EMPTY",
            "allocations": [],
            "cash_rupees": wallet["balance_rupees"],
            "metrics": None,
            "notice": "No holdings; risk ratios are unavailable rather than zero risk estimates.",
        }
    if any(
        row.data_status in {"DEVELOPMENT DATA", "FIXTURE", "UNAVAILABLE", "STALE"}
        for row in holdings
    ):
        return {
            "status": "UNAVAILABLE",
            "allocations": [],
            "cash_rupees": wallet["balance_rupees"],
            "metrics": None,
            "notice": "Current weights require sourced non-fixture quotes; simulated/stale prices cannot establish risk",
        }
    total = (
        sum(int(Decimal(str(row.current_value_rupees)) * 100) for row in holdings)
        + wallet["balance_paise"]
    )
    if total <= 0:
        return {
            "status": "UNAVAILABLE",
            "metrics": None,
            "allocations": [],
            "notice": "Positive account value required for weights",
        }
    allocations = []
    for holding in holdings:
        exchange = "BSE" if holding.symbol.endswith(".BO") else "NSE"
        instrument = await resolve_instrument(db, holding.symbol, exchange)
        allocations.append(
            {
                "instrument_id": instrument.id,
                "symbol": holding.symbol,
                "exchange": exchange,
                "value_rupees": holding.current_value_rupees,
                "weight": int(Decimal(str(holding.current_value_rupees)) * 100) / total,
                "source": holding.source,
                "data_status": holding.data_status,
            }
        )
    await db.commit()
    provider = get_market_provider()
    semaphore = asyncio.Semaphore(3)

    async def load(symbol):
        async with semaphore:
            return adjusted_series(
                await asyncio.wait_for(provider.get_historical_prices(symbol, timeframe="1Y"), 25),
                source=provider.provider_name(),
            )

    histories = await asyncio.gather(
        *(load(row["symbol"]) for row in allocations), return_exceptions=True
    )
    unavailable = [
        row["symbol"]
        for row, history in zip(allocations, histories)
        if isinstance(history, BaseException)
    ]
    if unavailable:
        return {
            "status": "UNAVAILABLE",
            "allocations": allocations,
            "cash_rupees": wallet["balance_rupees"],
            "metrics": None,
            "unavailable": unavailable,
            "notice": "Adjusted aligned histories are unavailable. No unadjusted or fixture substitution was used.",
        }
    benchmark = None
    try:
        benchmark = await load("NIFTY50")
    except Exception:
        pass
    try:
        metrics = scenario(
            dict(zip([row["symbol"] for row in allocations], histories)),
            {row["symbol"]: row["weight"] for row in allocations},
            benchmark,
        )
    except ValueError as error:
        return {
            "status": "UNAVAILABLE",
            "allocations": allocations,
            "cash_rupees": wallet["balance_rupees"],
            "metrics": None,
            "notice": str(error),
        }
    return {
        "status": "HISTORICAL_SCENARIO",
        "allocations": allocations,
        "cash_rupees": wallet["balance_rupees"],
        "metrics": metrics,
        "provider": provider.provider_name(),
        "as_of": datetime.now(timezone.utc).isoformat(),
        "benchmark_status": "AVAILABLE" if metrics["benchmark_observations"] else "UNAVAILABLE",
        "notice": "A current-weight historical scenario, not cash-flow-adjusted account returns. Adjustment is provider-reported.",
    }
