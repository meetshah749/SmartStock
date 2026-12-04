from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app
from app.services import alert_service
from tests.test_financial_integrity import account


@pytest.mark.asyncio
async def test_owned_financial_filters_separate_annual_and_quarterly_periods():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        owner = await account(client)
        other = await account(client, "fundamental-screen-other@example.com")
        annual = {"symbol": "TATASTEEL", "kind": "income", "period_type": "annual", "period_start": "2024-04-01", "period_end": "2025-03-31", "published_at": "2025-05-01T00:00:00Z", "currency": "INR", "scale": "1", "scope": "consolidated", "provider": "Owner-supplied test disclosure", "source_url": "https://example.com/annual", "version": "1", "values": {"revenue": "100", "net_income": "10"}, "rights_confirmed": True, "is_fixture": False}
        assert (await client.post("/api/v1/research/statements", headers=owner, json=annual)).status_code == 201
        quarter = annual | {"period_type": "quarterly", "period_start": "2025-04-01", "period_end": "2025-06-30", "published_at": "2025-08-01T00:00:00Z", "values": {"revenue": "1000", "net_income": "500"}}
        assert (await client.post("/api/v1/research/statements", headers=owner, json=quarter)).status_code == 201
        filters = {"query": "TATASTEEL", "min_revenue": 500, "min_profit_margin": 40}
        assert (await client.post("/api/v1/workspace/screener", headers=owner, json=filters)).json()["results"] == []
        quarterly = await client.post("/api/v1/workspace/screener", headers=owner, json=filters | {"financial_period": "quarterly"})
        assert quarterly.json()["results"][0]["profit_margin"] == 50
        assert quarterly.json()["results"][0]["financial_status"] == "USER_IMPORTED"
        assert (await client.post("/api/v1/workspace/screener", headers=other, json=filters | {"financial_period": "quarterly"})).json()["results"] == []


@pytest.mark.asyncio
async def test_volume_alert_crossing_and_wrong_instrument_rejection(monkeypatch):
    now = datetime.now(timezone.utc) - timedelta(seconds=10)
    quote = {"symbol": "TATASTEEL", "exchange": "NSE", "price": 155, "currency": "INR", "volume": 50, "source": "Explicit sourced-quote test payload", "data_status": "SNAPSHOT", "timestamp": now.isoformat()}
    monkeypatch.setattr(alert_service.get_market_provider(), "get_stock_quote", AsyncMock(side_effect=lambda symbol: dict(quote)))
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        owner = await account(client)
        assert (await client.post("/api/v1/workspace/alerts", headers=owner, json={"symbol": "TATASTEEL", "direction": "above", "metric": "volume", "threshold": "100"})).status_code == 201
        await client.post("/api/v1/workspace/alerts/evaluate", headers=owner)
        quote.update(symbol="TCS", volume=200, timestamp=(now + timedelta(seconds=1)).isoformat())
        invalid = await client.post("/api/v1/workspace/alerts/evaluate", headers=owner)
        assert len(invalid.json()["unavailable"]) == 1
        quote.update(symbol="TATASTEEL", timestamp=(now + timedelta(seconds=2)).isoformat())
        valid = await client.post("/api/v1/workspace/alerts/evaluate", headers=owner)
        assert len(valid.json()["triggered"]) == 1
        events = (await client.get("/api/v1/workspace/notifications", headers=owner)).json()
        assert "volume 100.00" in events[0]["message"]


@pytest.mark.asyncio
async def test_explicit_development_lab_run_reuse_and_owned_exports():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        owner = await account(client)
        payload = {"symbol": "TATASTEEL", "exchange": "NSE", "start_date": "2024-01-01", "end_date": "2024-03-01", "initial_capital": "10000", "strategy": {"type": "buy_hold"}, "allow_development_data": True}
        rejected = await client.post("/api/v1/backtesting/run", headers=owner, json=payload | {"allow_development_data": False})
        assert rejected.status_code == 503
        response = await client.post("/api/v1/backtesting/run", headers=owner, json=payload)
        assert response.status_code == 200, response.text
        result = response.json()
        assert result["data"]["status"] == "DEVELOPMENT DATA"
        assert result["data"]["is_fixture"] is True
        assert result["request"]["strategy"]["type"] == "buy_hold"
        assert "hypothetical" in result["notice"]
        exported = await client.get(f"/api/v1/backtesting/runs/{result['backtest_id']}/export", headers=owner)
        assert exported.json() == result
        other = await account(client, "backtest-export-other@example.com")
        assert (await client.get(f"/api/v1/backtesting/runs/{result['backtest_id']}/export?format=csv", headers=other)).status_code == 404


@pytest.mark.asyncio
async def test_explicit_paper_reset_archives_data_is_owned_and_retries_do_not_reset_again():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        owner = await account(client)
        other = await account(client, "paper-reset-other@example.com")
        await client.post("/api/v1/orders/buy", headers=owner, json={"symbol": "TATASTEEL", "quantity": 1})
        await client.post("/api/v1/orders/limits", headers=owner, json={"symbol": "TATASTEEL", "side": "BUY", "quantity": 1, "limit_price_paise": 15000, "client_key": "pre-reset-intent"})
        payload = {"confirmation": "RESET VIRTUAL ACCOUNT", "client_key": "reset-1"}
        assert (await client.post("/api/v1/portfolio/reset", headers=owner, json=payload | {"confirmation": "not confirmed"})).status_code == 422
        reset = await client.post("/api/v1/portfolio/reset", headers=owner, json=payload)
        assert reset.status_code == 200, reset.text
        archive_id = reset.json()["archive_id"]
        archive = await client.get(f"/api/v1/documents/report/{archive_id}", headers=owner)
        assert archive.json()["data"]["data"]["positions"][0]["cost_basis_paise"] == 15500
        assert (await client.get(f"/api/v1/documents/report/{archive_id}", headers=other)).status_code == 404
        assert (await client.delete(f"/api/v1/documents/report/{archive_id}", headers=owner)).status_code == 409
        balance = (await client.get("/api/v1/wallet/balance", headers=owner)).json()
        assert (balance["balance_paise"], balance["reserved_paise"]) == (50000, 0)
        assert (await client.get("/api/v1/portfolio/holdings", headers=owner)).json() == []
        assert len((await client.get("/api/v1/orders", headers=owner)).json()) == 1
        assert (await client.get("/api/v1/orders/limits", headers=owner)).json()[0]["status"] == "CANCELLED"
        await client.post("/api/v1/orders/buy", headers=owner, json={"symbol": "TATASTEEL", "quantity": 1})
        replay = await client.post("/api/v1/portfolio/reset", headers=owner, json=payload)
        assert replay.json()["archive_id"] == archive_id
        assert (await client.get("/api/v1/wallet/balance", headers=owner)).json()["balance_paise"] == 34500
        assert len((await client.get("/api/v1/portfolio/holdings", headers=owner)).json()) == 1
        await client.post("/api/v1/portfolio/snapshots", headers=owner)
        performance = (await client.get("/api/v1/portfolio/performance", headers=owner)).json()
        assert performance["metrics"]["start_equity_paise"] == 50000
        assert performance["metrics"]["observed_pnl_paise"] == 0
