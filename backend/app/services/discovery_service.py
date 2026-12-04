import asyncio
from datetime import datetime, timezone

from pydantic import ValidationError

from app.integrations.market_data.errors import ProviderUnavailable
from app.market.equity_universe import INDIAN_EQUITY_UNIVERSE
from app.schemas.market import MarketOverview, QuoteSnapshot, SectorSample

TRACKED = ["RELIANCE", "TCS", "INFY", "HDFCBANK", "ICICIBANK", "SBIN", "ITC", "TATASTEEL"]


def summarize(quotes: list[dict]):
    valid = []
    for quote in quotes:
        try:
            valid.append(QuoteSnapshot.model_validate(quote))
        except ValidationError:
            continue
    changes = [quote for quote in valid if quote.change_percent is not None]
    sectors = {}
    for quote in changes:
        name = INDIAN_EQUITY_UNIVERSE.get(quote.symbol, {}).get("sector")
        if name:
            sectors.setdefault(name, []).append(quote.change_percent)
    return {
        "quotes": valid,
        "gainers": sorted(
            (quote for quote in changes if quote.change_percent > 0),
            key=lambda quote: quote.change_percent,
            reverse=True,
        )[:5],
        "losers": sorted(
            (quote for quote in changes if quote.change_percent < 0),
            key=lambda quote: quote.change_percent,
        )[:5],
        "most_active": sorted(
            (quote for quote in valid if quote.volume is not None and quote.volume > 0),
            key=lambda quote: quote.volume,
            reverse=True,
        )[:5],
        "breadth": {
            "advancing": sum(quote.change_percent > 0 for quote in changes),
            "declining": sum(quote.change_percent < 0 for quote in changes),
            "unchanged": sum(quote.change_percent == 0 for quote in changes),
            "observed": len(changes),
        }
        if changes
        else None,
        "sectors": [
            SectorSample(
                sector=name,
                average_change_percent=round(sum(values) / len(values), 4),
                observed=len(values),
            )
            for name, values in sorted(sectors.items())
        ],
    }


async def overview(provider):
    unavailable = {
        "exchange_breadth": "A complete, entitled exchange-wide feed is not configured. Breadth below covers only the disclosed tracked sample.",
        "sector_indices": "Licensed sector-index feed not configured. Sector values are tracked-stock averages, not index returns.",
        "earnings_calendar": "No verified structured earnings-calendar provider is configured.",
        "corporate_actions": "No authorized corporate-action calendar feed is configured.",
        "global_markets": "Global instrument coverage and entitlements have not been validated for this adapter.",
        "trading_calendar": "Year-specific holidays and special sessions require the configured provider's verified calendar.",
    }

    async def retrieve(loader, key):
        try:
            return await asyncio.wait_for(loader(), timeout=20)
        except (ProviderUnavailable, asyncio.TimeoutError):
            unavailable[key] = (
                "The selected provider is unavailable or unconfigured. No replacement prices were used."
            )
            return []

    indices, quotes = await asyncio.gather(
        retrieve(provider.get_market_indices, "indices"),
        retrieve(lambda: provider.get_bulk_quotes(TRACKED), "quotes"),
    )
    valid_indices = []
    for row in indices:
        try:
            valid_indices.append(QuoteSnapshot.model_validate(row))
        except ValidationError:
            continue
    if not valid_indices:
        unavailable.setdefault("indices", "No valid index snapshots were returned.")
    result = summarize(quotes)
    return MarketOverview(
        provider=provider.provider_name(),
        retrieved_at=datetime.now(timezone.utc).isoformat(),
        scope="Curated eight-stock Indian research sample; not the whole exchange",
        expected_instruments=len(TRACKED),
        observed_instruments=len(result["quotes"]),
        indices=valid_indices,
        unavailable=unavailable,
        notice="Coverage, prices and timestamps belong to the selected source. Missing records are omitted; no future profitability is implied.",
        **result,
    )
