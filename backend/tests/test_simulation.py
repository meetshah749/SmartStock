"""Independent paise conservation and lifecycle acceptance on disposable accounts."""

import asyncio
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock

import pytest
from fastapi import HTTPException
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select, update

from app.main import app
from app.models.simulation import EquitySnapshot, ExecutionSnapshot
from app.models.trading import Order, Portfolio
from app.models.users import User
from app.services import trading_policy, trading_service
from tests.conftest import TestSessionLocal
from tests.test_financial_integrity import account


def intent(key="limit-1", **changes):
    return (
        dict(
            symbol="TATASTEEL",
            exchange="NSE",
            side="BUY",
            quantity=2,
            limit_price_paise=16000,
            client_key=key,
        )
        | changes
    )


@pytest.mark.asyncio
async def test_fee_snapshot_replay_and_full_liquidation_conserve_cash():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        headers = await account(client)
        fees = await client.put(
            "/api/v1/orders/fees", headers=headers, json={"flat_paise": 7, "basis_points": 25}
        )
        assert fees.json()["version"] == 1
        keyed = headers | {"Idempotency-Key": "fee-buy"}
        buy = await client.post(
            "/api/v1/orders/buy", headers=keyed, json={"symbol": "TATASTEEL", "quantity": 2}
        )
        assert buy.status_code == 201, buy.text
        # 31000 * .0025 = 77.5 -> 78, plus 7 = 85 paise.
        assert buy.json()["fee_paise"] == 85
        assert buy.json()["cash_delta_paise"] == -31085
        assert buy.json()["instrument_id"]
        assert buy.json()["provenance"]["data_status"] == "DEVELOPMENT DATA"
        await client.put(
            "/api/v1/orders/fees", headers=headers, json={"flat_paise": 2, "basis_points": 0}
        )
        replay = await client.post(
            "/api/v1/orders/buy", headers=keyed, json={"symbol": "TATASTEEL", "quantity": 2}
        )
        assert replay.json() == buy.json()
        sell = await client.post(
            "/api/v1/orders/sell", headers=headers, json={"symbol": "TATASTEEL", "quantity": 2}
        )
        assert sell.json()["cash_delta_paise"] == 30998
        assert (await client.get("/api/v1/wallet/balance", headers=headers)).json()[
            "balance_paise"
        ] == 49913
        async with TestSessionLocal() as db:
            portfolio = await db.scalar(select(Portfolio))
            assert portfolio.realized_pnl_paise == -87
            assert portfolio.total_invested_paise == 0
            assert await db.scalar(select(func.count()).select_from(ExecutionSnapshot)) == 2


@pytest.mark.asyncio
async def test_reservation_blocks_market_spend_and_releases_on_idempotent_cancel():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        headers = await account(client)
        response = await client.post("/api/v1/orders/limits", headers=headers, json=intent())
        assert response.status_code == 201, response.text
        row = response.json()
        assert row["reserved_paise"] == 32000
        balance = (await client.get("/api/v1/wallet/balance", headers=headers)).json()
        assert (balance["balance_paise"], balance["available_paise"]) == (50000, 18000)
        duplicate = await client.post("/api/v1/orders/limits", headers=headers, json=intent())
        assert duplicate.json()["id"] == row["id"]
        assert (
            await client.post("/api/v1/orders/limits", headers=headers, json=intent(quantity=1))
        ).status_code == 409
        blocked = await client.post(
            "/api/v1/orders/buy", headers=headers, json={"symbol": "TATASTEEL", "quantity": 2}
        )
        assert blocked.status_code == 400
        for _ in range(2):
            cancelled = await client.post(
                f"/api/v1/orders/limits/{row['id']}/cancel", headers=headers
            )
            assert cancelled.json()["status"] == "CANCELLED"
        assert (await client.get("/api/v1/wallet/balance", headers=headers)).json()[
            "available_paise"
        ] == 50000
        terminal = await client.post(f"/api/v1/orders/limits/{row['id']}/evaluate", headers=headers)
        assert terminal.json()["intent"]["status"] == "CANCELLED"
        assert (await client.get("/api/v1/orders", headers=headers)).json() == []


@pytest.mark.asyncio
async def test_concurrent_limit_fills_use_frozen_fees_and_execute_once():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        headers = await account(client)
        await client.put(
            "/api/v1/orders/fees", headers=headers, json={"flat_paise": 5, "basis_points": 0}
        )
        row = (await client.post("/api/v1/orders/limits", headers=headers, json=intent())).json()
        assert row["reserved_paise"] == 32005
        await client.put(
            "/api/v1/orders/fees", headers=headers, json={"flat_paise": 1000, "basis_points": 1000}
        )
        results = await asyncio.gather(
            *[
                client.post(f"/api/v1/orders/limits/{row['id']}/evaluate", headers=headers)
                for _ in range(2)
            ]
        )
        assert [result.status_code for result in results] == [200, 200]
        assert all(result.json()["intent"]["status"] == "FILLED" for result in results)
        assert len({result.json()["intent"]["order_id"] for result in results}) == 1
        orders = (await client.get("/api/v1/orders", headers=headers)).json()
        assert len(orders) == 1
        assert orders[0]["fee_paise"] == 5
        assert (await client.get("/api/v1/wallet/balance", headers=headers)).json()[
            "available_paise"
        ] == 18995
        assert (
            await client.post(f"/api/v1/orders/limits/{row['id']}/cancel", headers=headers)
        ).status_code == 409


@pytest.mark.asyncio
async def test_limit_no_crossing_invalid_quote_and_failed_fill_keep_reservations(monkeypatch):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        headers = await account(client)
        row = (
            await client.post(
                "/api/v1/orders/limits", headers=headers, json=intent(limit_price_paise=15000)
            )
        ).json()
        path = f"/api/v1/orders/limits/{row['id']}/evaluate"
        result = await client.post(path, headers=headers)
        assert result.json()["intent"]["status"] == "PENDING"
        mock = AsyncMock(
            return_value={
                "symbol": "TATASTEEL",
                "company_name": "Fixture",
                "price": 140,
                "currency": "INR",
                "exchange": "NSE",
                "data_status": "STALE",
                "source": "Fixture",
            }
        )
        monkeypatch.setattr(trading_service.market_provider, "get_stock_quote", mock)
        assert (await client.post(path, headers=headers)).status_code == 503
        mock.return_value["data_status"] = "DEVELOPMENT DATA"
        mock.return_value["price"] = 0
        assert (await client.post(path, headers=headers)).status_code == 503
        assert (await client.get("/api/v1/orders/limits", headers=headers)).json()[0][
            "status"
        ] == "PENDING"
        assert (await client.get("/api/v1/wallet/balance", headers=headers)).json()[
            "reserved_paise"
        ] == 30000


@pytest.mark.asyncio
async def test_sell_reservations_owner_isolation_and_snapshots():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        owner = await account(client)
        other = await account(client, "simulation-other@example.com")
        await client.post(
            "/api/v1/orders/buy", headers=owner, json={"symbol": "TATASTEEL", "quantity": 2}
        )
        row = (
            await client.post(
                "/api/v1/orders/limits",
                headers=owner,
                json=intent(side="SELL", quantity=1, limit_price_paise=15000),
            )
        ).json()
        assert (
            await client.post(
                "/api/v1/orders/sell", headers=owner, json={"symbol": "TATASTEEL", "quantity": 2}
            )
        ).status_code == 400
        assert (await client.get("/api/v1/orders/limits", headers=other)).json() == []
        assert (
            await client.post(f"/api/v1/orders/limits/{row['id']}/evaluate", headers=other)
        ).status_code == 404
        assert (
            await client.post(f"/api/v1/orders/limits/{row['id']}/cancel", headers=other)
        ).status_code == 404
        snapshot = await client.post("/api/v1/portfolio/snapshots", headers=owner)
        assert snapshot.status_code == 201, snapshot.text
        assert snapshot.json()["cash_paise"] == 19000
        assert snapshot.json()["equity_paise"] == 50000
        assert snapshot.json()["positions"][0]["value_paise"] == 31000
        assert (await client.get("/api/v1/portfolio/snapshots", headers=other)).json() == []
        assert (
            await client.post(f"/api/v1/orders/limits/{row['id']}/evaluate", headers=owner)
        ).json()["intent"]["status"] == "FILLED"
        assert (
            await client.post(
                "/api/v1/orders/sell", headers=owner, json={"symbol": "TATASTEEL", "quantity": 1}
            )
        ).status_code == 201


@pytest.mark.asyncio
async def test_failed_snapshot_has_no_persisted_observation(monkeypatch):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        headers = await account(client)
        await client.post(
            "/api/v1/orders/buy", headers=headers, json={"symbol": "TATASTEEL", "quantity": 1}
        )
        monkeypatch.setattr(
            trading_service.market_provider, "get_stock_quote", AsyncMock(return_value=None)
        )
        assert (
            await client.post("/api/v1/portfolio/snapshots", headers=headers)
        ).status_code == 503
        async with TestSessionLocal() as db:
            assert await db.scalar(select(func.count()).select_from(EquitySnapshot)) == 0
            assert await db.scalar(select(func.count()).select_from(Order)) == 1


@pytest.mark.parametrize(
    "status,age", [("STALE", 0), ("SNAPSHOT", 901), ("SNAPSHOT", -120), ("UNKNOWN", 0)]
)
def test_execution_rejects_unavailable_stale_or_future_source(status, age):
    with pytest.raises(HTTPException):
        trading_policy.validate_execution_quote(
            {
                "data_status": status,
                "source": "Explicit timestamp fixture",
                "currency": "INR",
                "exchange": "NSE",
                "timestamp": (datetime.now(timezone.utc) - timedelta(seconds=age)).isoformat(),
            }
        )


def test_fee_arithmetic_half_paise_and_large_notional_are_exact():
    assert trading_policy.fee_paise(5, {"flat_paise": 3, "basis_points": 1000}) == 4
    assert (
        trading_policy.fee_paise(9007199254740993, {"flat_paise": 0, "basis_points": 1})
        == 900719925474
    )


@pytest.mark.asyncio
async def test_competing_reservations_fill_cancel_race_and_admin_conserve_cash():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        headers = await account(client)
        competing = await asyncio.gather(
            *[
                client.post("/api/v1/orders/limits", headers=headers, json=intent(key=f"race-{i}"))
                for i in range(2)
            ]
        )
        assert sorted(response.status_code for response in competing) == [201, 400]
        row = next(response.json() for response in competing if response.status_code == 201)
        async with TestSessionLocal() as db:
            await db.execute(update(User).values(is_admin=True))
            user_id = await db.scalar(select(User.id))
            await db.commit()
        adjustment = await client.post(
            f"/api/v1/admin/users/{user_id}/adjust-wallet",
            headers=headers,
            json={"amount_rupees": 1, "mode": "set", "reason": "Explicit reservation fixture"},
        )
        assert adjustment.status_code == 409, adjustment.text
        missing = await client.post(
            "/api/v1/admin/users/00000000-0000-0000-0000-000000000000/adjust-wallet",
            headers=headers,
            json={"amount_rupees": 1, "mode": "set", "reason": "Explicit missing-wallet fixture"},
        )
        assert missing.status_code == 404
        results = await asyncio.gather(
            *[
                client.post(f"/api/v1/orders/limits/{row['id']}/{action}", headers=headers)
                for action in ["evaluate", "cancel"]
            ]
        )
        assert all(response.status_code in {200, 409} for response in results)
        state = (await client.get("/api/v1/orders/limits", headers=headers)).json()[0]["status"]
        orders = (await client.get("/api/v1/orders", headers=headers)).json()
        balance = (await client.get("/api/v1/wallet/balance", headers=headers)).json()
        assert balance["reserved_paise"] == 0
        assert balance["balance_paise"] == (19000 if state == "FILLED" else 50000)
        assert len(orders) == (1 if state == "FILLED" else 0)


@pytest.mark.asyncio
async def test_wrong_instrument_quote_and_fee_insolvency_leave_no_financial_writes(monkeypatch):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        headers = await account(client)
        wrong = AsyncMock(
            return_value={
                "symbol": "TCS",
                "exchange": "NSE",
                "company_name": "Fixture",
                "price": 1,
                "currency": "INR",
                "data_status": "DEVELOPMENT DATA",
            }
        )
        monkeypatch.setattr(trading_service.market_provider, "get_stock_quote", wrong)
        result = await client.post(
            "/api/v1/orders/buy", headers=headers, json={"symbol": "TATASTEEL", "quantity": 1}
        )
        assert result.status_code == 503
        wrong.return_value["symbol"] = "TATASTEEL"
        await client.post(
            "/api/v1/orders/buy", headers=headers, json={"symbol": "TATASTEEL", "quantity": 1}
        )
        await client.put(
            "/api/v1/orders/fees", headers=headers, json={"flat_paise": 101, "basis_points": 0}
        )
        result = await client.post(
            "/api/v1/orders/sell", headers=headers, json={"symbol": "TATASTEEL", "quantity": 1}
        )
        assert result.status_code == 400
        assert (await client.get("/api/v1/wallet/balance", headers=headers)).json()[
            "balance_paise"
        ] == 49900
        assert len((await client.get("/api/v1/orders", headers=headers)).json()) == 1
