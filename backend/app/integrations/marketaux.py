"""Private excerpt-only news; exact entity mapping, bounded cache and safe errors."""

import asyncio
from datetime import datetime, timedelta, timezone

import httpx

from app.core.config import settings
from app.integrations.market_data.async_cache import AsyncTTLCache
from app.integrations.request_budget import take_budget

_cache = AsyncTTLCache(maxsize=64)
_blocked_until = None


def normalize_article(raw, *, symbol, exchange):
    suffix = ".NS" if exchange == "NSE" else ".BO"
    expected = symbol.upper().removesuffix(suffix) + suffix
    entities = [
        item
        for item in raw.get("entities", [])
        if item.get("symbol", "").upper() == expected and item.get("country", "").lower() == "in"
    ]
    if not entities:
        raise ValueError("No exact Indian venue/entity match")
    published = datetime.fromisoformat(raw["published_at"].replace("Z", "+00:00"))
    now = datetime.now(timezone.utc)
    if published.tzinfo is None or published > now or published < now - timedelta(days=30):
        raise ValueError("Article outside the requested publication window")
    from app.services.intelligence_service import canonical_url

    if not str(raw.get("url", "")).startswith("https://"):
        raise ValueError("News source must use HTTPS")

    return {
        "instruments": [{"symbol": symbol, "exchange": exchange}],
        "title": raw["title"],
        "excerpt": (raw.get("description") or raw.get("snippet") or "")[:1000],
        "source": "Marketaux / " + str(raw.get("source") or "unknown publisher")[:170],
        "url": canonical_url(raw["url"]),
        "published_at": published,
        "rights_confirmed": True,
        "is_fixture": False,
    }


async def fetch_news(symbol, exchange="NSE", *, client_factory=None):
    global _blocked_until
    if settings.MARKET_DATA_USAGE != "private" or settings.ENVIRONMENT == "production":
        return {"status": "PRIVATE_USE_ONLY", "articles": []}
    if not settings.MARKETAUX_API_KEY:
        return {"status": "UNCONFIGURED", "articles": []}
    if _blocked_until and datetime.now(timezone.utc) < _blocked_until:
        return {"status": "RATE_LIMITED", "articles": []}
    expected = symbol.upper().removesuffix(".NS").removesuffix(".BO") + (
        ".NS" if exchange == "NSE" else ".BO"
    )

    async def load():
        global _blocked_until
        async with (client_factory or httpx.AsyncClient)(
            timeout=20, follow_redirects=False
        ) as client:
            for attempt in range(3):
                if not take_budget("marketaux", 25):
                    return {"status": "LOCAL_DAILY_BUDGET_EXHAUSTED", "articles": []}
                try:
                    response = await client.get(
                        "https://api.marketaux.com/v1/news/all",
                        params={
                            "api_token": settings.MARKETAUX_API_KEY,
                            "symbols": expected,
                            "countries": "in",
                            "language": "en",
                            "filter_entities": "true",
                            "sort": "published_at",
                            "published_after": (
                                datetime.now(timezone.utc) - timedelta(days=30)
                            ).strftime("%Y-%m-%d"),
                            "limit": 3,
                        },
                    )
                    if response.status_code == 429:
                        # Never burn a daily quota with automatic retries.
                        _blocked_until = datetime.now(timezone.utc) + timedelta(hours=1)
                        return {"status": "RATE_LIMITED", "articles": []}
                    if response.status_code >= 500 and attempt < 2:
                        await asyncio.sleep(2**attempt)
                        continue
                    if response.status_code in [401, 403]:
                        return {"status": "AUTH_OR_PLAN_REJECTED", "articles": []}
                    response.raise_for_status()
                    payload = response.json()
                    result, rejected = [], 0
                    for raw in payload.get("data", [])[:3]:
                        try:
                            result.append(normalize_article(raw, symbol=symbol, exchange=exchange))
                        except (KeyError, ValueError, TypeError):
                            rejected += 1
                    return {
                        "status": "AVAILABLE" if result else "NO_MATCHING_NEWS",
                        "articles": result,
                        "rejected": rejected,
                        "source": "Marketaux",
                        "notice": "Private API-supplied headlines/excerpts only. Maximum3articles per request; exact venue match. Publisher facts/rights are not independently verified; local sentiment is a model interpretation, not a human label.",
                    }
                except (httpx.TimeoutException, httpx.NetworkError):
                    if attempt < 2:
                        await asyncio.sleep(2**attempt)
                        continue
                    return {"status": "NETWORK_UNAVAILABLE", "articles": []}
                except (httpx.HTTPError, ValueError, TypeError):
                    return {"status": "INVALID_OR_UNAVAILABLE", "articles": []}

    result = await _cache.get(expected, 3600, load)
    if result["status"] != "AVAILABLE":
        _cache.values.pop(expected, None)
    return result


async def synchronize(db, user, symbol, exchange="NSE"):
    from fastapi import HTTPException
    from pydantic import ValidationError

    from app.schemas.research import ArticleImport
    from app.services.intelligence_service import import_article

    result = await fetch_news(symbol, exchange)
    imported, rejected = [], result.get("rejected", 0)
    for article in result.pop("articles"):
        try:
            imported.append(await import_article(db, user, ArticleImport.model_validate(article)))
        except (ValidationError, HTTPException):
            await db.rollback()
            rejected += 1
    duplicates = sum(bool(row.get("duplicate")) for row in imported)
    return {
        **result,
        "imported": len(imported) - duplicates,
        "duplicates": duplicates,
        "rejected": rejected,
    }
