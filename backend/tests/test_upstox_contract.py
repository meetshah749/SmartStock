import httpx
import pytest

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
