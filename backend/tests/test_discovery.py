from unittest.mock import AsyncMock

import pytest

from app.integrations.market_data.errors import ProviderUnavailable
from app.services.discovery_service import overview, summarize


def quote(symbol, change, price=100, volume=10):
    return dict(
        symbol=symbol,
        price=price,
        currency="INR",
        source="Labelled fixture",
        data_status="DEVELOPMENT DATA",
        change_percent=change,
        volume=volume,
    )


def test_sample_breadth_excludes_missing_changes_and_invalid_quotes():
    result = summarize(
        [
            quote("TCS", 2),
            quote("INFY", -1),
            quote("ITC", 0),
            quote("SBIN", None),
            quote("RELIANCE", 3, price=float("nan")),
        ]
    )
    assert len(result["quotes"]) == 4
    assert result["breadth"] == dict(advancing=1, declining=1, unchanged=1, observed=3)
    assert [row.symbol for row in result["gainers"]] == ["TCS"]
    assert [row.symbol for row in result["losers"]] == ["INFY"]
    technology = next(row for row in result["sectors"] if row.observed == 2)
    assert technology.average_change_percent == 0.5
    assert "not a sector index" in technology.methodology


@pytest.mark.asyncio
async def test_provider_failure_exposes_unavailable_without_replacement_quotes():
    provider = AsyncMock()
    provider.provider_name = lambda: "Unavailable fixture"
    provider.get_bulk_quotes.side_effect = ProviderUnavailable("FIXTURE", "Fixture failure")
    provider.get_market_indices.return_value = []
    result = await overview(provider)
    assert result.observed_instruments == 0
    assert result.expected_instruments == 8
    assert result.breadth is None
    assert result.quotes == []
    assert "quotes" in result.unavailable
    assert "indices" in result.unavailable
    assert "exchange_breadth" in result.unavailable
