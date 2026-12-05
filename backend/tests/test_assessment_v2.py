from copy import deepcopy
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock

import httpx
import pytest

from app.main import app
from app.services import assessment_service as service
from app.services.market_data_service import get_market_provider

NOW = datetime(2026, 12, 5, 10, tzinfo=timezone.utc)


class FixedDateTime(datetime):
    @classmethod
    def now(cls, tz=None):
        return NOW.astimezone(tz or timezone.utc)


def bars(symbol, n=230):
    days, day = [], NOW.date() - timedelta(days=1)
    while len(days) < n:
        if day.weekday() < 5:
            days.append(day)
        day -= timedelta(days=1)
    return [
        dict(
            timestamp=f"{day}T00:00:00+05:30",
            open=100 + i * 0.1,
            high=101 + i * 0.1,
            low=99 + i * 0.1,
            close=100 + i * 0.1,
            volume=100,
            source="Explicit assessment fixture",
            currency="INR",
            symbol=symbol,
            bar_interval="1d",
            data_status="DEVELOPMENT DATA",
        )
        for i, day in enumerate(reversed(days))
    ]


def provider(monkeypatch):
    monkeypatch.setattr(service, "datetime", FixedDateTime)
    histories = {symbol: bars(symbol) for symbol in ("TCS", "INFY", "NIFTY50")}

    async def history(symbol, timeframe, **kwargs):
        assert timeframe == "1Y"
        assert (kwargs["end"] - kwargs["start"]).days == 450
        return deepcopy(histories.get(symbol, []))

    return SimpleNamespace(
        get_historical_prices=AsyncMock(side_effect=history),
        get_stock_quote=AsyncMock(
            return_value={
                "price": 999,
                "currency": "INR",
                "timestamp": NOW.isoformat(),
                "data_status": "LIVE",
                "source": "Separate quote fixture",
            }
        ),
        provider_name=lambda: "Explicit assessment fixture",
    ), histories


@pytest.mark.asyncio
async def test_shared_fetches_and_candle_version_cache_without_quote_mixing(monkeypatch):
    source, histories = provider(monkeypatch)
    original = service.assess
    calculations = []

    def calculate(*args, **kwargs):
        calculations.append(1)
        return original(*args, **kwargs)

    monkeypatch.setattr(service, "assess", calculate)
    import asyncio

    first, duplicate, other = await asyncio.gather(
        service.assessment(source, "TCS"),
        service.assessment(source, "TCS"),
        service.assessment(source, "INFY"),
    )
    assert first == duplicate
    assert first["reference"]["close"] == histories["TCS"][-1]["close"] != 999
    assert first["current_quote"]["price"] == 999
    assert first["dimensions"]["relative_strength"]["status"] == "Neutral"
    assert other["status"] == "TECHNICAL_ASSESSMENT"
    assert source.get_historical_prices.await_count == 3  # Two stocks, one common benchmark.
    assert len(calculations) == 2
    for key in list(source.assessment_cache.values):
        if key.startswith("assessment:"):
            source.assessment_cache.values.pop(key)
    await service.assessment(source, "TCS")
    assert source.get_historical_prices.await_count == 3
    assert len(calculations) == 2
    # Same last candle timestamp, corrected historical input => new calculation.
    histories["TCS"][-30]["high"] += 1
    for key in list(source.assessment_cache.values):
        if key.startswith(("assessment:", "daily:TCS:")):
            source.assessment_cache.values.pop(key)
    await service.assessment(source, "TCS")
    assert len(calculations) == 3


@pytest.mark.asyncio
@pytest.mark.parametrize("missing_last", [False, True])
async def test_observed_benchmark_session_gaps_are_not_bridged(monkeypatch, missing_last):
    source, histories = provider(monkeypatch)
    del histories["TCS"][-1 if missing_last else -10]
    result = await service.assessment(source, "TCS")
    assert result["status"] == "UNAVAILABLE"
    assert "omits observed benchmark sessions" in result["summary"]
    assert len(result["data_completeness"]["missing_sessions"]) == 1
    assert result["supporting_signals"] == []


@pytest.mark.asyncio
async def test_missing_benchmark_does_not_destroy_available_stock_evidence(monkeypatch):
    source, histories = provider(monkeypatch)
    histories["NIFTY50"] = []
    result = await service.assessment(source, "TCS")
    assert result["status"] == "TECHNICAL_ASSESSMENT"
    assert result["dimensions"]["relative_strength"]["status"] == "Unavailable"
    assert result["indicators"]["sma200"] is not None


@pytest.mark.asyncio
async def test_api_preserves_legacy_shape_and_discloses_rich_metrics(monkeypatch):
    source, _ = provider(monkeypatch)
    app.dependency_overrides[get_market_provider] = lambda: source
    try:
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            response = await client.get("/api/v1/stocks/TCS/assessment")
        assert response.status_code == 200
        result = response.json()
        assert (
            set(
                (
                    "symbol",
                    "status",
                    "stance",
                    "summary",
                    "supporting_signals",
                    "risks",
                    "what_changes_it",
                    "notice",
                    "rule_score",
                    "indicators",
                )
            )
            <= result.keys()
        )
        assert (
            set(("trend", "momentum", "volume", "volatility", "relative_strength"))
            == result["dimensions"].keys()
        )
        assert result["methodology_version"] == "transparent-technical-v2"
        assert result["monitoring_conditions"][0]["threshold"] > 0
        assert "confidence_percent" not in result
    finally:
        app.dependency_overrides.pop(get_market_provider, None)


@pytest.mark.asyncio
async def test_failures_keep_truthful_legacy_unavailable_response(monkeypatch):
    source, _ = provider(monkeypatch)
    source.get_historical_prices.side_effect = RuntimeError("Private provider error")
    result = await service.assessment(source, "TCS")
    assert result["status"] == "UNAVAILABLE"
    assert "Private provider error" not in str(result)
    assert result["methodology_version"] == "transparent-technical-v2"
