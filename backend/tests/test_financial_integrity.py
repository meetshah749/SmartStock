import asyncio
from unittest.mock import AsyncMock

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import delete, func, select

from app.main import app
from app.models.trading import Order, OrderIntent
from app.models.wallets import Wallet
from app.services import portfolio_service, trading_service
from tests.conftest import TestSessionLocal


async def account(client, email="integrity@example.com"):
    result = await client.post(
        "/api/v1/auth/register",
        json=dict(
            email=email,
            password="FixturePassword123!",
            full_name="Fixture trader",
            terms_of_service=True,
            privacy_policy=True,
            risk_disclaimer=True,
        ),
    )
    assert result.status_code == 201
    return {"Authorization": "Bearer " + result.json()["access_token"]}


@pytest.mark.asyncio
async def test_retry_replays_original_order_without_quote_and_rejects_payload_changes(monkeypatch):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        headers = await account(client)
        headers["Idempotency-Key"] = "fixture-order-1"
        body = {"symbol": "TATASTEEL", "quantity": 1}
        first = await client.post("/api/v1/orders/buy", headers=headers, json=body)
        assert first.status_code == 201
        monkeypatch.setattr(
            trading_service.market_provider,
            "get_stock_quote",
            AsyncMock(side_effect=RuntimeError("Must not fetch quote on replay")),
        )
        replay = await client.post("/api/v1/orders/buy", headers=headers, json=body)
        assert replay.status_code == 201
        assert replay.json() == first.json()
        assert (
            await client.post("/api/v1/orders/buy", headers=headers, json=body | {"quantity": 2})
        ).status_code == 409
        assert (
            await client.post("/api/v1/orders/sell", headers=headers, json=body)
        ).status_code == 409
        async with TestSessionLocal() as db:
            assert await db.scalar(select(func.count()).select_from(Order)) == 1
            assert await db.scalar(select(func.count()).select_from(OrderIntent)) == 1


@pytest.mark.asyncio
async def test_concurrent_duplicate_orders_and_user_scoping():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        first = await account(client)
        second = await account(client, "other-integrity@example.com")
        body = {"symbol": "TATASTEEL", "quantity": 1}
        first["Idempotency-Key"] = second["Idempotency-Key"] = "same-key"
        results = await asyncio.gather(
            *[client.post("/api/v1/orders/buy", headers=first, json=body) for _ in range(2)]
        )
        assert [result.status_code for result in results] == [201, 201]
        assert results[0].json()["id"] == results[1].json()["id"]
        other = await client.post("/api/v1/orders/buy", headers=second, json=body)
        assert other.status_code == 201
        assert other.json()["id"] != results[0].json()["id"]
        balance = (await client.get("/api/v1/wallet/balance", headers=first)).json()[
            "balance_paise"
        ]
        assert balance == 34500


@pytest.mark.asyncio
async def test_failed_order_does_not_consume_key():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        headers = await account(client)
        headers["Idempotency-Key"] = "retry-after-validation"
        assert (
            await client.post(
                "/api/v1/orders/buy", headers=headers, json={"symbol": "TATASTEEL", "quantity": 100}
            )
        ).status_code == 400
        assert (
            await client.post(
                "/api/v1/orders/buy", headers=headers, json={"symbol": "TATASTEEL", "quantity": 1}
            )
        ).status_code == 201


@pytest.mark.asyncio
async def test_missing_wallet_never_invents_balance():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        headers = await account(client)
        async with TestSessionLocal() as db:
            await db.execute(delete(Wallet))
            await db.commit()
        for path in ["/wallet/balance", "/portfolio", "/auth/me"]:
            response = await client.get("/api/v1" + path, headers=headers)
            assert response.status_code == 503
            assert "no substitute balance" in response.json()["detail"]


@pytest.mark.asyncio
async def test_valuation_rejects_missing_quotes_and_uses_decimal_paise(monkeypatch):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        headers = await account(client)
        assert (
            await client.post(
                "/api/v1/orders/buy", headers=headers, json={"symbol": "TATASTEEL", "quantity": 3}
            )
        ).status_code == 201
        monkeypatch.setattr(
            portfolio_service.market_provider, "get_stock_quote", AsyncMock(return_value=None)
        )
        for path in ["/portfolio", "/portfolio/holdings"]:
            assert (await client.get("/api/v1" + path, headers=headers)).status_code == 503
        monkeypatch.setattr(
            portfolio_service.market_provider,
            "get_stock_quote",
            AsyncMock(
                return_value={
                    "price": "155.005",
                    "currency": "INR",
                    "data_status": "DEVELOPMENT DATA",
                    "source": "Explicit test fixture",
                }
            ),
        )
        summary = (await client.get("/api/v1/portfolio", headers=headers)).json()
        assert summary["current_value_rupees"] == 465.03
        assert summary["unrealized_pnl_rupees"] == 0.03
        assert summary["valuation_status"] == "DEVELOPMENT DATA"
