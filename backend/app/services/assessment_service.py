"""Bounded, cached source-backed technical assessment and research shortlist."""

import asyncio
import hashlib
import json
from datetime import datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

from app.integrations.market_data.async_cache import AsyncTTLCache
from app.market.equity_universe import INDIAN_EQUITY_UNIVERSE
from app.market.symbols import normalize_symbol
from app.services.discovery_service import TRACKED
from smartstock_ml.assessment import VERSION, AssessmentRules, assess, prepare_history, stamp


def cache_for(provider):
    if not hasattr(provider, "assessment_cache"):
        provider.assessment_cache = AsyncTTLCache(maxsize=256)
    return provider.assessment_cache


async def assessment(provider, symbol):
    symbol = normalize_symbol(symbol)
    now = datetime.now(timezone.utc)
    local = now.astimezone(ZoneInfo("Asia/Kolkata"))
    # Yahoo end is exclusive, Upstox inclusive. The common validator excludes
    # unfinished/future sessions from either provider before calculation.
    end = local.date() + timedelta(days=1)
    cache = cache_for(provider)

    async def daily(instrument):
        async def fetch():
            try:
                return await asyncio.wait_for(
                    provider.get_historical_prices(
                        instrument, "1Y", start=end - timedelta(days=450), end=end
                    ),
                    timeout=30,
                )
            except Exception:
                return []

        return await cache.get(f"daily:{instrument}:{end}", 300, fetch)

    async def quote():
        try:
            return await asyncio.wait_for(provider.get_stock_quote(symbol), timeout=8)
        except Exception:
            return None

    async def load():
        missing = []
        try:
            history, benchmark, current_quote = await asyncio.gather(
                daily(symbol), daily("NIFTY50"), quote()
            )
            completed, quality = prepare_history(history, symbol, now, AssessmentRules())
            # Fail explicitly on sessions observed in the same provider's Nifty
            # history but absent in this stock. Never mistake weekends/holidays
            # absent from both histories for missing sessions.
            try:
                observed_benchmark, _ = prepare_history(
                    benchmark, "NIFTY50", now, AssessmentRules()
                )
            except (ValueError, TypeError, KeyError):
                observed_benchmark = []
            stock_dates = {
                stamp(row).astimezone(ZoneInfo("Asia/Kolkata")).date() for row in completed
            }
            benchmark_dates = {
                stamp(row).astimezone(ZoneInfo("Asia/Kolkata")).date() for row in observed_benchmark
            }
            missing = sorted(
                d for d in benchmark_dates if min(stock_dates) <= d and d not in stock_dates
            )
            if missing and completed[-1].get("source") == (
                observed_benchmark[-1].get("source") if observed_benchmark else None
            ):
                raise ValueError(
                    "Stock history omits observed benchmark sessions; gap/suspension review required"
                )
            payload = [
                [{k: v for k, v in row.items() if k != "retrieved_at"} for row in values]
                for values in (completed, benchmark)
            ]
            digest = hashlib.sha256(
                json.dumps(payload, sort_keys=True, default=str).encode()
            ).hexdigest()
            calculation_key = (
                f"calculation:{symbol}:1d:{completed[-1]['timestamp']}:{VERSION}:{digest}"
            )

            async def calculate():
                return await asyncio.to_thread(
                    assess, history, symbol, benchmark_history=benchmark, now=now
                )

            result = await cache.get(calculation_key, 86400, calculate)
            # Age/completion metadata belongs to this request, even if the
            # mathematical calculation was reused from the previous date.
            result["data_completeness"].update(quality)
            result["source_metadata"] = {
                "provider": provider.provider_name(),
                "history_source": completed[-1].get("source"),
                "retrieved_at": history[-1].get("retrieved_at"),
                "interval": "1d",
                "currency": completed[-1].get("currency"),
                "adjustment_status": result["adjustment_status"],
                "quote_basis": "Separate timestamped quote; excluded from daily technical calculations",
            }
            result["current_quote"] = (
                {
                    k: current_quote.get(k)
                    for k in ("price", "currency", "timestamp", "source", "data_status")
                }
                if isinstance(current_quote, dict)
                else {"status": "UNAVAILABLE"}
            )
            result["data_completeness"]["missing_sessions"] = [d.isoformat() for d in missing]
            result["data_completeness"]["benchmark_session_check"] = (
                "OBSERVED_DATES_CHECKED" if observed_benchmark else "UNAVAILABLE"
            )
            result["company_name"] = INDIAN_EQUITY_UNIVERSE.get(symbol, {}).get(
                "company_name", symbol
            )
            return result
        except Exception as cause:
            reason = (
                str(cause)
                if isinstance(cause, ValueError)
                else "Provider history or calculation unavailable"
            )
            return {
                "symbol": symbol,
                "status": "UNAVAILABLE",
                "stance": "Insufficient data",
                "summary": "Technical assessment unavailable: " + reason,
                "supporting_signals": [],
                "risks": [reason],
                "what_changes_it": ["Retry when valid source history is available."],
                "notice": "No replacement signal or recommendation was generated.",
                "methodology_version": VERSION,
                "calculated_at": now.isoformat(),
                "data_completeness": {
                    "status": "UNAVAILABLE",
                    "reason": reason,
                    "missing_sessions": [d.isoformat() for d in missing],
                },
            }

    key = f"assessment:{symbol}:{end}:{local.time() >= time(16, 15)}:{VERSION}"
    result = await cache.get(key, 300, load)
    if result["status"] == "UNAVAILABLE":
        # A failure gets a brief cooldown, not the successful-analysis TTL.
        entry = cache.values.get(key)
        if entry:
            cache.values[key] = (cache.clock() + 30, entry[1])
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
