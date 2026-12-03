"""
Market Data Service Abstraction and Factory for SmartStock AI.
Exports BaseMarketDataProvider, TrueDataProvider, and FallbackBenchmarkProvider.
Injects the appropriate provider depending on environment configuration.
"""

import logging
from typing import Optional

from app.core.config import settings
from app.integrations.market_data.base import BaseMarketDataProvider
from app.integrations.market_data.benchmark_provider import FallbackBenchmarkProvider
from app.integrations.market_data.truedata_provider import TrueDataProvider
from app.integrations.market_data.yahoo_provider import YahooFinanceProvider

logger = logging.getLogger(__name__)

_singleton_provider: Optional[BaseMarketDataProvider] = None


def get_market_provider() -> BaseMarketDataProvider:
    """
    Dependency injection helper for FastAPI.
    Prefers a real external feed when configured; otherwise falls back to Yahoo Finance
    and then the benchmark reference feed as a last resort.
    """
    global _singleton_provider
    if _singleton_provider is not None:
        return _singleton_provider

    provider_name = str(getattr(settings, "MARKET_DATA_PROVIDER", "yahoo")).lower().strip()

    if provider_name == "truedata":
        _singleton_provider = (
            TrueDataProvider()
            if settings.TRUEDATA_USERNAME and settings.TRUEDATA_PASSWORD
            else YahooFinanceProvider()
        )
        logger.info(
            "[MarketDataProvider] Initialized %s (%s).",
            _singleton_provider.provider_name(),
            "TrueData credentials configured"
            if isinstance(_singleton_provider, TrueDataProvider)
            else "Yahoo Finance selected",
        )
    elif provider_name == "benchmark_fixture":
        _singleton_provider = FallbackBenchmarkProvider()
        logger.info(
            "[MarketDataProvider] Initialized FallbackBenchmarkProvider (benchmark fixture selected)."
        )
    else:
        _singleton_provider = YahooFinanceProvider()
        logger.info(
            "[MarketDataProvider] Initialized YahooFinanceProvider (real public market data selected)."
        )

    return _singleton_provider


async def close_market_provider() -> None:
    """Release provider resources and allow a fresh application lifecycle."""
    global _singleton_provider
    provider, _singleton_provider = _singleton_provider, None
    if isinstance(provider, TrueDataProvider):
        if provider._ws is not None:
            await provider._ws.close()
        await provider._client.aclose()
