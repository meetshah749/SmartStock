import asyncio
import math
from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy import func, select

from app.market.equity_universe import INDIAN_EQUITY_UNIVERSE
from app.models.research import SavedScreen
from app.services.market_data_service import get_market_provider
from smartstock_ml.technical_indicators import compute_indicators_series


def finite(value):
    return isinstance(value, (float, int)) and not isinstance(value, bool) and math.isfinite(value)


def matches(row, filters):
    for field, low, high in [
        ("price", filters.min_price, filters.max_price),
        ("change_percent", filters.min_change, filters.max_change),
        ("rsi14", filters.min_rsi, filters.max_rsi),
    ]:
        if low is not None and (not finite(row.get(field)) or row[field] < low):
            return False
        if high is not None and (not finite(row.get(field)) or row[field] > high):
            return False
    if filters.min_volume is not None and (
        not finite(row.get("volume")) or row["volume"] < filters.min_volume
    ):
        return False
    if filters.above_sma20 and (not finite(row.get("sma20")) or row["price"] <= row["sma20"]):
        return False
    return True


async def metrics(symbols, technical=False):
    provider = get_market_provider()
    quotes = await provider.get_bulk_quotes(symbols)
    semaphore = asyncio.Semaphore(3)

    async def enrich(row):
        row = dict(row)
        row.update(rsi14=None, sma20=None, atr14=None)
        if technical:
            try:
                async with semaphore:
                    history = await asyncio.wait_for(
                        provider.get_historical_prices(
                            row.get("provider_instrument_key")
                            or (
                                row["symbol"]
                                + (
                                    ".BO"
                                    if row.get("exchange") == "BSE"
                                    and not row["symbol"].endswith(".BO")
                                    else ""
                                )
                            ),
                            timeframe="3M",
                        ),
                        timeout=20,
                    )
                indicators = compute_indicators_series(history)["latest"]
                row.update(
                    rsi14=indicators["rsi"], sma20=indicators["sma20"], atr14=indicators["atr14"]
                )
                row["technical_as_of"] = history[-1]["timestamp"] if history else None
            except Exception:
                row["technical_status"] = "UNAVAILABLE"
        if row.get("exchange") == "BSE" and not row["symbol"].endswith(".BO"):
            row["symbol"] += ".BO"
        return row

    return await asyncio.gather(
        *(enrich(row) for row in quotes if finite(row.get("price")) and row["price"] > 0)
    )


async def screen(filters):
    universe = [
        (symbol, info)
        for symbol, info in INDIAN_EQUITY_UNIVERSE.items()
        if (not filters.sector or info.get("sector", "").casefold() == filters.sector.casefold())
        and (
            not filters.query
            or filters.query.casefold() in (symbol + " " + info["company_name"]).casefold()
        )
    ]
    symbols = [
        symbol + (".BO" if filters.exchange == "BSE" else "")
        for symbol, _ in universe[: filters.limit]
    ]
    technical = filters.min_rsi is not None or filters.max_rsi is not None or filters.above_sma20
    rows = await metrics(symbols, technical)
    rows = [row for row in rows if row.get("exchange") == filters.exchange]
    for row in rows:
        row["sector"] = INDIAN_EQUITY_UNIVERSE.get(
            row["symbol"].removesuffix(".BO").removesuffix(".NS"), {}
        ).get("sector")
    return {
        "results": [row for row in rows if matches(row, filters)],
        "coverage": {
            "catalog_candidates": len(universe),
            "requested": len(symbols),
            "observed": len(rows),
            "bounded": len(universe) > len(symbols),
        },
        "provider": get_market_provider().provider_name(),
        "as_of": datetime.now(timezone.utc).isoformat(),
        "notice": "Filters apply to the first bounded curated-directory sample, not the entire exchange. BSE listings require selected-provider verification. Missing metrics never match constrained filters.",
    }


async def save_screen(db, user, payload):
    count = await db.scalar(
        select(func.count()).select_from(SavedScreen).where(SavedScreen.user_id == user.id)
    )
    if count >= 30:
        raise HTTPException(409, "Maximum 30 saved screens per account")
    item = SavedScreen(user_id=user.id, name=payload.name, filters=payload.filters.model_dump())
    db.add(item)
    await db.commit()
    return {"id": item.id, "name": item.name, "filters": item.filters}


async def compare(symbols):
    symbols = list(dict.fromkeys(symbol.strip().upper() for symbol in symbols))
    if not 2 <= len(symbols) <= 6 or any(len(symbol) > 80 for symbol in symbols):
        raise HTTPException(422, "Compare two to six distinct instruments")
    rows = await metrics(symbols, technical=True)
    return {
        "instruments": rows,
        "requested": symbols,
        "missing": [
            symbol
            for symbol in symbols
            if not any(
                row["symbol"] == symbol or row.get("provider_instrument_key") == symbol
                for row in rows
            )
        ],
        "notice": "Common snapshot/technical metrics; no invented fundamentals, winner probability or investment recommendation.",
    }
