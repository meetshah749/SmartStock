from datetime import date
from unittest.mock import AsyncMock

import pytest
from fastapi import HTTPException

from app.integrations.market_data.upstox_provider import UpstoxProvider
from app.integrations.market_data.yahoo_provider import YahooFinanceProvider
from app.services import backtesting_service as service


def fixture_bars(source, adjustment):
    return [
        dict(
            timestamp=f"2024-01-0{day}T00:00:00+05:30",
            open=100,
            high=102,
            low=99,
            close=101,
            volume=100,
            source=source,
            data_status="HISTORICAL",
            bar_interval="1d",
            adjustment_status=adjustment,
        )
        for day in [1, 2, 3]
    ]


@pytest.mark.asyncio
async def test_upstox_inclusive_dates_and_explicit_adjustment_opt_in(monkeypatch):
    provider = UpstoxProvider(token="FAKE_FIXTURE_TOKEN")
    provider.get_stock_quote = AsyncMock(return_value={"price": 100, "currency": "INR"})
    provider.get_historical_prices = AsyncMock(return_value=fixture_bars("Upstox", "UNVERIFIED"))
    monkeypatch.setattr(service, "get_market_provider", lambda: provider)
    try:
        with pytest.raises(HTTPException) as error:
            await service._fetch_daily_history("TEST", "BSE", date(2024, 1, 1), date(2024, 1, 3))
        assert error.value.status_code == 422
        assert "adjustment is unverified" in error.value.detail
        rows, symbol = await service._fetch_daily_history(
            "TEST", "BSE", date(2024, 1, 1), date(2024, 1, 3), allow_unverified_adjustment=True
        )
        assert symbol == "TEST.BO"
        provider.get_stock_quote.assert_awaited_with("TEST.BO")
        assert provider.get_historical_prices.call_args.kwargs["end"] == "2024-01-03"
        assert len(rows) == 3
    finally:
        await provider.close()


@pytest.mark.asyncio
async def test_yahoo_exclusive_end_and_rejects_mixed_source(monkeypatch):
    provider = YahooFinanceProvider()
    provider.get_stock_quote = AsyncMock(return_value={"price": 100, "currency": "INR"})
    bars = fixture_bars("Yahoo Finance", "PROVIDER_AUTO_ADJUSTED")
    provider.get_historical_prices = AsyncMock(return_value=bars)
    monkeypatch.setattr(service, "get_market_provider", lambda: provider)
    await service._fetch_daily_history("TEST", "NSE", date(2024, 1, 1), date(2024, 1, 3))
    assert provider.get_historical_prices.call_args.kwargs["end"] == "2024-01-04"
    bars[1]["source"] = "Explicit unrelated fixture"
    with pytest.raises(HTTPException) as error:
        await service._fetch_daily_history(
            "TEST", "NSE", date(2024, 1, 1), date(2024, 1, 3), allow_unverified_adjustment=True
        )
    assert error.value.status_code == 422
    with pytest.raises(HTTPException):
        await service._fetch_daily_history("TEST.BO", "NSE", date(2024, 1, 1), date(2024, 1, 3))
