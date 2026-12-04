import asyncio
from unittest.mock import AsyncMock, Mock

import pytest
from fastapi import HTTPException
from httpx import ASGITransport, AsyncClient

from app.api.v1.market import market_events, sync_access, sync_symbols
from app.core.config import settings
from app.integrations.market_data.upstox_provider import UpstoxProvider
from app.main import app
from app.services.market_sync_service import MarketHub, catalog


def quote(symbol="TCS", price=100, stamp="2026-12-04T09:00:00+00:00"):
    return {
        "symbol": symbol,
        "price": price,
        "timestamp": stamp,
        "provider_instrument_key": "NSE_EQ|TCS",
        "data_status": "LIVE",
    }


def test_cursor_traversal_global_filter_sort_and_invalidation():
    first = catalog()
    assert len(first["records"]) == 10
    symbols, cursor = [], None
    while True:
        page = catalog(cursor=cursor)
        symbols.extend(row["symbol"] for row in page["records"])
        cursor = page["next_cursor"]
        if not cursor:
            break
    assert len(symbols) == first["total"] == len(set(symbols))
    assert symbols == sorted(symbols, key=str.casefold)
    assert catalog(q="TATASTEEL")["records"][0]["symbol"] == "TATASTEEL"
    assert len(catalog(exchange="BSE")["records"]) == 10
    names = catalog(sort="company_name")["records"]
    assert names == sorted(names, key=lambda row: row["company_name"].casefold())
    with pytest.raises(HTTPException) as exc:
        catalog(q="other", cursor=first["next_cursor"])
    assert exc.value.status_code == 409
    with pytest.raises(HTTPException):
        sync_symbols("UNKNOWN")


@pytest.mark.asyncio
async def test_overlap_requests_deduplicated_and_failure_has_cooldown():
    provider = AsyncMock()
    provider.get_bulk_quotes.return_value = [quote()]
    hub = MarketHub(provider)
    await asyncio.gather(hub.refresh(["TCS"]), hub.refresh(["TCS", "INFY"]))
    assert provider.get_bulk_quotes.call_args_list[0].args == (["TCS"],)
    assert provider.get_bulk_quotes.call_args_list[1].args == (["INFY"],)
    provider.get_bulk_quotes.side_effect = RuntimeError("provider offline")
    await hub.refresh(["SBIN"])
    await hub.refresh(["SBIN"])
    assert provider.get_bulk_quotes.await_count == 3
    assert hub.records["TCS"]["price"] == 100


def test_checkpoint_no_changes_replay_gap_restart_and_out_of_order():
    provider = Mock()
    hub = MarketHub(provider)
    hub.ingest(quote())
    snapshot = hub.changes(["TCS"], "", 0)
    assert snapshot["reset"] and len(snapshot["records"]) == 1
    heartbeat = hub.changes(["TCS"], hub.version, 1)
    assert not heartbeat["reconciliation_required"]
    assert heartbeat["records"] == heartbeat["updates"] == []
    hub.ingest(quote())
    hub.ingest(quote(price=99, stamp="2026-12-03T09:00:00+00:00"))
    assert hub.sequence == 1
    hub.ingest(quote(price=102, stamp="2026-12-04T09:00:01+00:00"))
    replay = hub.changes(["TCS"], hub.version, 1)
    assert not replay["reset"]
    assert replay["updates"][0]["fields"]["price"] == 102
    assert "company_name" not in replay["updates"][0]["fields"]
    assert hub.changes(["INFY"], hub.version, 1)["updates"] == []
    hub.events.popleft()
    assert hub.changes(["TCS"], hub.version, 0)["reset"]
    assert hub.changes(["TCS"], "restarted-worker", 2)["reset"]


def test_stream_ticks_normalize_merge_and_preserve_identity():
    hub = MarketHub(AsyncMock())
    hub.ingest(quote())
    hub.tick(
        {
            "type": "quote",
            "data": {
                "instrument_id": "NSE_EQ|TCS",
                "price": 110,
                "prev_close": 100,
                "timestamp": "2026-12-04T09:00:01+00:00",
            },
        }
    )
    assert hub.records["TCS"]["instrument_id"] == "NSE:TCS"
    assert hub.records["TCS"]["change_percent"] == 10


def test_stream_bootstraps_without_rest_and_clears_provider_failure():
    provider = Mock(spec=UpstoxProvider)
    provider.stream = Mock(symbol_keys={"TCS": "NSE_EQ|TCS"})
    hub = MarketHub(provider)
    hub.failed = True
    hub.tick(
        {
            "type": "quote",
            "data": {
                "instrument_id": "NSE_EQ|TCS",
                "price": 110,
                "prev_close": 100,
                "timestamp": "2026-12-04T09:00:01+00:00",
            },
        }
    )
    assert hub.records["TCS"]["company_name"]
    assert hub.records["TCS"]["price"] == 110
    assert hub.records["TCS"]["provider_instrument_key"] == "NSE_EQ|TCS"
    assert hub.failed is False


@pytest.mark.asyncio
async def test_master_index_avoids_whole_master_copies_on_each_lookup():
    provider = UpstoxProvider(token="fixture-only")
    provider.ensure_access = Mock()
    provider.instruments = AsyncMock(
        return_value=[
            {
                "instrument_key": "NSE_EQ|TCS",
                "trading_symbol": "TCS",
                "exchange": "NSE",
                "name": "Explicit instrument fixture",
            }
        ]
    )
    try:
        rows = await asyncio.gather(*(provider.instrument("TCS") for _ in range(10)))
        assert provider.instruments.await_count == 1
        rows[0]["name"] = "Changed caller copy"
        assert (await provider.instrument("NSE_EQ|TCS"))["name"] == "Explicit instrument fixture"
        provider._instrument_index_expires = 0
        await provider.instrument("TCS")
        assert provider.instruments.await_count == 2
    finally:
        await provider.close()


@pytest.mark.asyncio
async def test_http_catalog_validation_and_changes():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        await check_http(client)


async def check_http(client):
    response = await client.get("/api/v1/market/catalog")
    assert response.status_code == 200 and len(response.json()["records"]) == 10
    assert (await client.get("/api/v1/market/catalog?limit=500")).status_code == 422
    assert (await client.get("/api/v1/market/catalog?sort=price")).status_code == 422
    first = (await client.get("/api/v1/market/changes?symbols=TCS")).json()
    heartbeat = (
        await client.get(
            "/api/v1/market/changes",
            params={
                "symbols": "TCS",
                "version": first["version"],
                "since": first["sequence"],
            },
        )
    ).json()
    assert heartbeat["records"] == heartbeat["updates"] == []


@pytest.mark.asyncio
async def test_personal_quote_transport_requires_active_configured_owner(monkeypatch):
    provider = Mock(spec=UpstoxProvider)
    provider.ensure_access = Mock()
    monkeypatch.setattr("app.api.v1.market.get_market_provider", lambda: provider)
    monkeypatch.setattr(settings, "UPSTOX_PERSONAL_USER_ID", "owner-fixture")
    user = Mock(id="other-fixture", is_active=True)
    authenticate = AsyncMock(return_value=user)
    monkeypatch.setattr("app.api.v1.market.get_current_user", authenticate)
    with pytest.raises(HTTPException) as exc:
        await sync_access("Bearer fixture-only", db=None)
    assert exc.value.status_code == 403
    user.id = "owner-fixture"
    # Mock has dynamic attributes; provide a real hub to match the factory contract.
    provider.market_hub = MarketHub(provider)
    assert await sync_access("Bearer fixture-only", db=None) is provider.market_hub
    user.is_active = False
    with pytest.raises(HTTPException):
        await sync_access("Bearer fixture-only", db=None)


@pytest.mark.asyncio
async def test_sse_disconnect_releases_subscription():
    provider = Mock()
    provider.provider_name.return_value = "Fixture"
    provider.provider_status.return_value = "SNAPSHOT"
    provider.is_live_provider.return_value = False
    provider.get_bulk_quotes = AsyncMock(return_value=[quote()])
    provider.get_market_status = AsyncMock(return_value={"market_status": "CLOSED"})
    hub = MarketHub(provider)
    hub.subscribe, hub.unsubscribe = AsyncMock(), AsyncMock()
    request = Mock()
    request.is_disconnected = AsyncMock(return_value=False)
    response = await market_events(request, symbols="TCS", version="", since=0, hub=hub)
    frame = await anext(response.body_iterator)
    assert '"market_status": "CLOSED"' in frame
    await response.body_iterator.aclose()
    hub.unsubscribe.assert_awaited_once_with(["TCS"])
