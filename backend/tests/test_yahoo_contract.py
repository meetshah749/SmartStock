from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from app.integrations.market_data import yahoo_provider as module


@pytest.mark.asyncio
async def test_search_outside_catalog_resolves_provider_symbol(monkeypatch):
    monkeypatch.setattr(
        module.yf,
        "Search",
        lambda *args, **kwargs: SimpleNamespace(
            quotes=[{"symbol": "FIXTURE.NS", "quoteType": "EQUITY", "longname": "Fixture company"}]
        ),
    )
    provider = module.YahooFinanceProvider()
    provider.get_stock_quote = AsyncMock(
        return_value={"symbol": "FIXTURE.NS", "company_name": "Fixture"}
    )
    result = await provider.search_stocks("uncatalogued fixture company")
    assert result == [{"symbol": "FIXTURE.NS", "company_name": "Fixture company"}]


@pytest.mark.asyncio
async def test_search_outside_catalog_failure_returns_empty(monkeypatch):
    def fail(*args, **kwargs):
        raise RuntimeError("Explicit fixture failure")

    monkeypatch.setattr(module.yf, "Search", fail)
    assert await module.YahooFinanceProvider().search_stocks("uncatalogued fixture company") == []


@pytest.mark.asyncio
async def test_known_company_has_no_catalog_price_fallback():
    provider = module.YahooFinanceProvider()
    provider._fetch_ticker = AsyncMock(return_value=SimpleNamespace(fast_info={}, info={}))
    assert await provider.get_stock_quote("TCS") is None


@pytest.mark.asyncio
async def test_snapshot_does_not_invent_exchange_time_or_live_status():
    provider = module.YahooFinanceProvider()
    provider._fetch_ticker = AsyncMock(
        return_value=SimpleNamespace(
            fast_info={"lastPrice": 100, "currency": "INR", "previousClose": 80}
        )
    )
    result = await provider.get_stock_quote("TCS")
    assert result["change_percent"] == 25
    assert result["timestamp"] is None
    assert result["freshness"] == "UNKNOWN"
    assert result["is_live"] is False
    assert result["data_status"] == "SNAPSHOT_UNVERIFIED_DELAY"
