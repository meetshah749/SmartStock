"""Bounded, cached source-backed technical assessment and research shortlist."""

import asyncio
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from app.integrations.market_data.async_cache import AsyncTTLCache
from app.market.equity_universe import INDIAN_EQUITY_UNIVERSE
from app.market.symbols import normalize_symbol
from app.services.discovery_service import TRACKED
from smartstock_ml.assessment import assess


def cache_for(provider):
    if not hasattr(provider, "assessment_cache"):
        provider.assessment_cache = AsyncTTLCache(maxsize=256)
    return provider.assessment_cache


async def assessment(provider, symbol):
    symbol = normalize_symbol(symbol)
    end = datetime.now(ZoneInfo("Asia/Kolkata")).date() - timedelta(days=1)

    async def load():
        try:
            history = await asyncio.wait_for(
                provider.get_historical_prices(
                    symbol, "3M", start=end - timedelta(days=120), end=end
                ),
                timeout=35,
            )
            result = await asyncio.to_thread(assess, history, symbol)
            result["company_name"] = INDIAN_EQUITY_UNIVERSE.get(symbol, {}).get(
                "company_name", symbol
            )
            return result
        except Exception:
            return {
                "symbol": symbol,
                "status": "UNAVAILABLE",
                "stance": "Insufficient data",
                "summary": "A current technical assessment needs at least 60 valid completed daily bars and complete indicators.",
                "supporting_signals": [],
                "risks": [
                    "Source history is missing, stale, discontinuous or has insufficient indicator warmup."
                ],
                "what_changes_it": ["Retry when valid source history is available."],
                "notice": "No replacement signal or recommendation was generated.",
            }

    cache = cache_for(provider)
    result = await cache.get(f"assessment:{symbol}:{end}", 600, load)
    if result["status"] == "UNAVAILABLE":
        # A failure gets a brief cooldown, not the successful-analysis TTL.
        entry = cache.values.get(f"assessment:{symbol}:{end}")
        if entry:
            cache.values[f"assessment:{symbol}:{end}"] = (cache.clock() + 30, entry[1])
    return result


async def shortlist(provider):
    results = await asyncio.gather(*(assessment(provider, symbol) for symbol in TRACKED))
    eligible = [r for r in results if r["status"] == "TECHNICAL_ASSESSMENT"]
    candidates = sorted(
        (r for r in eligible if r["stance"] == "Positive setup"),
        key=lambda r: (-r["rule_score"], r["symbol"]),
    )[:3]
    return {
        "title": "SmartStock research shortlist",
        "scope": "Eight tracked NSE companies; not a scan of all listed stocks",
        "expected": len(TRACKED),
        "analyzed": len(eligible),
        "positive_count": sum(r["stance"] == "Positive setup" for r in eligible),
        "items": candidates,
        "assessments": results,
        "notice": "Ranked by disclosed technical-rule alignment, not expected return, suitability or ML confidence. No positive setup is shown when none meets the rules.",
    }
