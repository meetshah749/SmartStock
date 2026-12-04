from unittest.mock import AsyncMock

import pytest
from fastapi import HTTPException

from app.services.stock_service import get_stock_indicators


@pytest.mark.asyncio
async def test_indicator_api_preserves_bar_alignment_and_only_explicit_intraday_vwap():
    provider = AsyncMock()
    bars = [
        dict(
            timestamp="2026-12-03T09:15:00+05:30",
            high=12,
            low=8,
            close=10,
            volume=2,
            bar_interval="5m",
            source="Labelled fixture",
        )
    ]
    provider.get_historical_prices.return_value = bars
    result = await get_stock_indicators("TCS", "1D", provider)
    assert result["timestamps"] == [bars[0]["timestamp"]]
    assert result["indicators"]["session_vwap"] == [10]
    assert result["indicators"]["latest"]["rsi"] is None
    bars[0]["bar_interval"] = "1d"
    result = await get_stock_indicators("TCS", "1D", provider)
    assert result["indicators"]["session_vwap"] == [None]
    bars[0]["close"] = float("nan")
    with pytest.raises(HTTPException) as error:
        await get_stock_indicators("TCS", "1D", provider)
    assert error.value.status_code == 503
