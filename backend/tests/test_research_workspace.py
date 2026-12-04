import asyncio
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app
from app.services import alert_service, intelligence_service


async def register(client, email):
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "FixturePassword123!",
            "full_name": "Explicit fixture user",
            "terms_of_service": True,
            "privacy_policy": True,
            "risk_disclaimer": True,
        },
    )
    assert response.status_code == 201
    return {"Authorization": "Bearer " + response.json()["access_token"]}


@pytest.mark.asyncio
async def test_statement_import_publication_scope_fixture_and_owner_isolation():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        owner = await register(client, "statement-owner@example.com")
        other = await register(client, "statement-other@example.com")
        payload = {
            "symbol": "TCS",
            "exchange": "NSE",
            "kind": "income",
            "period_type": "annual",
            "period_start": "2024-04-01",
            "period_end": "2025-03-31",
            "published_at": "2025-05-01T00:00:00Z",
            "currency": "INR",
            "scale": "10000000",
            "scope": "consolidated",
            "provider": "Explicit labelled fixture",
            "source_url": "https://example.com/fixture-statement",
            "version": "fixture-v1",
            "values": {"revenue": "100", "net_income": "10"},
            "rights_confirmed": True,
            "is_fixture": True,
        }
        first = await client.post("/api/v1/research/statements", headers=owner, json=payload)
        assert first.status_code == 201, first.text
        duplicate = await client.post("/api/v1/research/statements", headers=owner, json=payload)
        assert duplicate.json()["duplicate"] is True
        path = "/api/v1/research/TCS/statements"
        assert (await client.get(path, headers=owner)).json()["statements"] == []
        data = (await client.get(path, headers=owner, params={"include_fixtures": True})).json()
        assert data["instrument_id"] != "TCS"
        assert data["statements"][0]["amounts"]["revenue"] == "1000000000"
        assert data["statements"][0]["metrics"]["net_margin_percent"] == "10.0"
        assert (
            await client.get(
                path,
                headers=owner,
                params={"include_fixtures": True, "as_of": "2025-04-01T00:00:00Z"},
            )
        ).json()["statements"] == []
        assert (await client.get(path, headers=other, params={"include_fixtures": True})).json()[
            "statements"
        ] == []
        assert (
            await client.post(
                "/api/v1/research/statements",
                headers=owner,
                json=payload | {"rights_confirmed": False},
            )
        ).status_code == 422


@pytest.mark.asyncio
async def test_article_deduplication_entity_links_and_unavailable_sentiment(monkeypatch):
    monkeypatch.setattr(intelligence_service, "sentiment", AsyncMock(return_value=None))
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        owner = await register(client, "news-owner@example.com")
        payload = {
            "instruments": [{"symbol": "TCS"}, {"symbol": "INFY"}],
            "title": "Explicit fixture company results",
            "excerpt": "Synthetic excerpt for contract testing only.",
            "source": "Explicit fixture source",
            "url": "https://example.com/fixture-news?utm_source=test",
            "published_at": "2026-01-01T10:00:00Z",
            "rights_confirmed": True,
            "is_fixture": True,
        }
        first = await client.post("/api/v1/research/articles", headers=owner, json=payload)
        assert first.status_code == 201, first.text
        second = await client.post(
            "/api/v1/research/articles",
            headers=owner,
            json=payload | {"url": "https://example.com/fixture-news"},
        )
        assert second.json()["id"] == first.json()["id"]
        for symbol in ["TCS", "INFY"]:
            response = await client.get(
                f"/api/v1/research/{symbol}/news", headers=owner, params={"include_fixtures": True}
            )
            assert len(response.json()["articles"]) == 1
            assert response.json()["articles"][0]["sentiment"] is None
        assert (await client.get("/api/v1/research/TCS/news", headers=owner)).json()[
            "articles"
        ] == []
        prediction = await client.get("/api/v1/research/TCS/prediction?horizon=5", headers=owner)
        assert prediction.status_code == 200
        assert prediction.json()["status"] == "UNAVAILABLE"


@pytest.mark.asyncio
async def test_saved_screens_are_owned_and_missing_metrics_never_match():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        owner = await register(client, "screen-owner@example.com")
        other = await register(client, "screen-other@example.com")
        saved = await client.post(
            "/api/v1/workspace/screens",
            headers=owner,
            json={"name": "Fixture screen", "filters": {"query": "TCS", "min_price": 1}},
        )
        assert saved.status_code == 201
        assert (await client.get("/api/v1/workspace/screens", headers=other)).json() == []
        assert (
            await client.delete("/api/v1/workspace/screens/" + saved.json()["id"], headers=other)
        ).status_code == 404
        result = await client.post(
            "/api/v1/workspace/screener", headers=owner, json={"query": "TCS", "min_price": 1}
        )
        assert result.status_code == 200
        assert "coverage" in result.json()
        comparison = await client.get("/api/v1/workspace/compare?symbols=TCS,INFY", headers=owner)
        assert comparison.status_code == 200
        assert len(comparison.json()["instruments"]) == 2


@pytest.mark.asyncio
async def test_alert_initial_baseline_concurrent_crossing_dedup_and_preferences(monkeypatch):
    now = datetime.now(timezone.utc) - timedelta(seconds=30)
    quote = {
        "symbol": "TCS", "exchange": "NSE",
        "price": 90,
        "currency": "INR",
        "source": "Explicit mock payload",
        "data_status": "SNAPSHOT",
        "timestamp": now.isoformat(),
    }
    monkeypatch.setattr(
        alert_service.get_market_provider(),
        "get_stock_quote",
        AsyncMock(side_effect=lambda symbol: dict(quote)),
    )
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        owner = await register(client, "alert-owner@example.com")
        created = await client.post(
            "/api/v1/workspace/alerts",
            headers=owner,
            json={"symbol": "TCS", "direction": "above", "threshold": "100"},
        )
        assert created.status_code == 201
        assert (await client.post("/api/v1/workspace/alerts/evaluate", headers=owner)).json()[
            "triggered"
        ] == []
        quote.update(price=110, timestamp=(now + timedelta(seconds=1)).isoformat())
        responses = await asyncio.gather(
            *(client.post("/api/v1/workspace/alerts/evaluate", headers=owner) for _ in range(2))
        )
        assert all(response.status_code == 200 for response in responses)
        events = (await client.get("/api/v1/workspace/notifications", headers=owner)).json()
        assert len(events) == 1
        assert (await client.post("/api/v1/workspace/alerts/evaluate", headers=owner)).json()[
            "triggered"
        ] == []
        assert (await client.post("/api/v1/workspace/notifications/deliver", headers=owner)).json()[
            "status"
        ] == "EMAIL_DISABLED"
        await client.put(
            "/api/v1/workspace/preferences", headers=owner, json={"in_app": False, "email": False}
        )
        quote.update(price=90, timestamp=(now + timedelta(seconds=2)).isoformat())
        await client.post("/api/v1/workspace/alerts/evaluate", headers=owner)
        quote.update(price=110, timestamp=(now + timedelta(seconds=3)).isoformat())
        assert (await client.post("/api/v1/workspace/alerts/evaluate", headers=owner)).json()[
            "triggered"
        ] == []


@pytest.mark.asyncio
async def test_empty_portfolio_risk_has_no_invented_ratios():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        owner = await register(client, "risk-owner@example.com")
        response = await client.get("/api/v1/portfolio/risk", headers=owner)
        assert response.status_code == 200, response.text
        assert response.json()["status"] == "EMPTY"
        assert response.json()["metrics"] is None
        assert response.json()["cash_rupees"] == 500


@pytest.mark.asyncio
async def test_nonempty_risk_adjusted_histories_and_missing_adjustment(monkeypatch):
    from app.services import portfolio_risk_service

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        owner = await register(client, "risk-scenario@example.com")
        order = await client.post(
            "/api/v1/orders/buy", headers=owner, json={"symbol": "TATASTEEL", "quantity": 1}
        )
        assert order.status_code == 201
        monkeypatch.setattr(
            portfolio_risk_service.get_market_provider(),
            "provider_name",
            lambda: "EXPLICIT ADJUSTED MOCK",
        )
        monkeypatch.setattr(
            portfolio_risk_service.get_market_provider(),
            "get_stock_quote",
            AsyncMock(
                return_value={
                    "symbol": "TATASTEEL",
                    "price": 155,
                    "currency": "INR",
                    "source": "EXPLICIT ADJUSTED MOCK",
                    "data_status": "SNAPSHOT",
                }
            ),
        )
        start = datetime(2024, 1, 1, tzinfo=timezone.utc)
        rows = [
            {
                "timestamp": (start + timedelta(days=index)).isoformat(),
                "close": 100 + index,
                "source": "EXPLICIT ADJUSTED MOCK",
                "bar_interval": "1d",
                "adjustment_status": "PROVIDER_AUTO_ADJUSTED",
                "data_status": "HISTORICAL",
            }
            for index in range(90)
        ]
        monkeypatch.setattr(
            portfolio_risk_service.get_market_provider(),
            "get_historical_prices",
            AsyncMock(return_value=rows),
        )
        response = await client.get("/api/v1/portfolio/risk", headers=owner)
        assert response.status_code == 200, response.text
        assert response.json()["status"] == "HISTORICAL_SCENARIO"
        assert response.json()["allocations"][0]["weight"] == 0.31
        assert response.json()["metrics"]["cash_weight"] == pytest.approx(0.69)
        assert response.json()["metrics"]["beta"] == pytest.approx(0.31)
        for row in rows:
            row["adjustment_status"] = "UNVERIFIED"
        response = await client.get("/api/v1/portfolio/risk", headers=owner)
        assert response.json()["status"] == "UNAVAILABLE"
        assert response.json()["metrics"] is None
