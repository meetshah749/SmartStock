from unittest.mock import AsyncMock

import httpx
import pytest

from app.core.config import settings
from app.integrations.market_data.errors import ProviderUnavailable
from app.integrations.market_data.upstox_provider import UpstoxProvider
from app.integrations.market_data.validation import validate_candle


@pytest.mark.asyncio
async def test_missing_upstox_token_never_calls_upstream():
    calls = []

    async def handler(request):
        calls.append(request)
        return httpx.Response(500)

    async with httpx.AsyncClient(
        base_url="https://api.upstox.com", transport=httpx.MockTransport(handler)
    ) as client:
        provider = UpstoxProvider(client=client, token="")
        with pytest.raises(ProviderUnavailable):
            await provider.get_stock_quote("TCS")
    assert calls == []


@pytest.mark.parametrize("value", [float("nan"), float("inf"), -1, 0])
def test_candle_rejects_invalid_price(value):
    assert not validate_candle(
        dict(
            timestamp="2026-12-03T09:15:00+05:30", open=100, high=110, low=90, close=value, volume=1
        )
    )


def test_upstox_snapshot_preserves_exchange_time_and_identity():
    row = dict(
        last_price=100,
        timestamp="2026-12-03T09:15:00+05:30",
        prev_close_price=80,
        ohlc=dict(open=90, high=110, low=85),
        volume=5,
    )
    item = dict(
        instrument_key="NSE_EQ|SIMULATED_TEST_ISIN",
        trading_symbol="TEST",
        exchange="NSE",
        name="Simulated fixture",
    )
    result = UpstoxProvider.normalize_quote(row, item)
    assert result["instrument_id"] == "NSE_EQ|SIMULATED_TEST_ISIN"
    assert result["change_percent"] == 25
    assert result["timestamp"] == "2026-12-03T03:45:00+00:00"
    assert result["is_live"] is False
    assert result["data_status"] == "SNAPSHOT"


@pytest.mark.asyncio
@pytest.mark.parametrize("status,attempts", [(401, 1), (403, 1), (400, 1), (429, 3), (503, 3)])
async def test_request_retry_budget_and_no_secret_in_errors(monkeypatch, status, attempts):
    monkeypatch.setattr(settings, "MARKET_DATA_USAGE", "private")
    monkeypatch.setattr(settings, "ENVIRONMENT", "development")
    monkeypatch.setattr("app.integrations.market_data.upstox_provider.asyncio.sleep", AsyncMock())
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(
            status, json={"secret": "DO_NOT_EXPOSE_FIXTURE"}, headers={"Retry-After": "999"}
        )

    async with httpx.AsyncClient(
        base_url="https://api.upstox.com", transport=httpx.MockTransport(handler)
    ) as client:
        provider = UpstoxProvider(client=client, token="FAKE_TEST_TOKEN")
        with pytest.raises(ProviderUnavailable) as error:
            await provider._request("/v3/market-quote/quotes")
        assert len(calls) == attempts
        assert "FAKE_TEST_TOKEN" not in str(error.value)
        assert "DO_NOT_EXPOSE_FIXTURE" not in str(error.value)
        if status in (401, 403):
            with pytest.raises(ProviderUnavailable):
                await provider._request("/v3/market-quote/quotes")
            assert len(calls) == 1


@pytest.mark.asyncio
async def test_historical_contract_sorts_deduplicates_and_rejects_invalid_bars():
    provider = UpstoxProvider(token="FAKE_TEST_TOKEN")
    provider.instrument = AsyncMock(return_value={"instrument_key": "NSE_EQ|FIXTURE"})
    provider._request = AsyncMock(
        return_value={
            "status": "success",
            "data": {
                "candles": [
                    ["2026-12-03T09:20:00+05:30", 100, 110, 90, 105, 5],
                    ["2026-12-03T09:15:00+05:30", 90, 100, 80, 95, 10],
                    ["2026-12-03T09:15:00+05:30", 90, 100, 80, 95, 10],
                    ["2026-12-03T09:25:00+05:30", 100, 90, 80, 105, 5],
                ]
            },
        }
    )
    try:
        bars = await provider.get_historical_prices("FIXTURE", "1D")
        assert [row["close"] for row in bars] == [95, 105]
        assert all(row["bar_interval"] == "5m" for row in bars)
        assert all(row["adjustment_status"] == "UNVERIFIED" for row in bars)
        assert all(row["data_status"] == "HISTORICAL" for row in bars)
    finally:
        await provider.close()
