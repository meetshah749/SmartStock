import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from app.main import app
from app.services import trading_service as orders
from app.models.trading import Portfolio
from tests.conftest import TestSessionLocal


@pytest.mark.asyncio
async def test_liquidation_conserves_exact_cost_basis(monkeypatch):
    prices = iter([1.00, 1.01, 1.02, 1.02])
    async def quote(symbol):
        return {'symbol': 'TEST', 'company_name': 'Test', 'currency': 'INR', 'price': next(prices), 'data_status': 'DEVELOPMENT DATA', 'source': 'Explicit accounting fixture', 'exchange': 'NSE'}
    monkeypatch.setattr(orders.market_provider, 'get_stock_quote', quote)
    async with AsyncClient(transport=ASGITransport(app=app), base_url='http://test') as client:
        reg = await client.post('/api/v1/auth/register', json={
            'email': 'rounding@example.com', 'password': 'Password123!', 'full_name': 'Cost Basis',
            'terms_of_service': True, 'privacy_policy': True, 'risk_disclaimer': True,
        })
        assert reg.status_code == 201
        headers = {'Authorization': 'Bearer ' + reg.json()['access_token']}
        for side, quantity in [('buy', 1), ('buy', 2), ('sell', 1), ('sell', 2)]:
            response = await client.post('/api/v1/orders/' + side, headers=headers,
                                         json={'symbol': 'TEST', 'quantity': quantity})
            assert response.status_code == 201, response.text
        wallet = await client.get('/api/v1/wallet/balance', headers=headers)
        assert wallet.json()['balance_paise'] == 50004
        async with TestSessionLocal() as db:
            portfolio = (await db.execute(select(Portfolio))).scalar_one()
            assert portfolio.total_invested_paise == 0
            assert portfolio.realized_pnl_paise == 4


@pytest.mark.parametrize('price', [0, -1, float('nan'), float('inf'), None])
def test_reject_invalid_execution_quotes(price):
    from fastapi import HTTPException
    with pytest.raises(HTTPException) as error:
        orders.execution_price_paise({'price': price, 'currency': 'INR'})
    assert error.value.status_code == 503


def test_reject_non_inr_execution():
    from fastapi import HTTPException
    with pytest.raises(HTTPException) as error:
        orders.execution_price_paise({'price': 10, 'currency': 'USD'})
    assert error.value.status_code == 400


@pytest.mark.asyncio
async def test_concurrent_buys_cannot_spend_the_same_wallet_balance(monkeypatch):
    import asyncio
    async def quote(symbol):
        return {"symbol": "TEST", "company_name": "Test", "currency": "INR", "price": 100, "data_status": "DEVELOPMENT DATA", "source": "Explicit concurrent fixture", "exchange": "NSE"}
    monkeypatch.setattr(orders.market_provider, "get_stock_quote", quote)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        reg = await client.post("/api/v1/auth/register", json={
            "email": "concurrency@example.com", "password": "Password123!", "full_name": "Concurrent Trader",
            "terms_of_service": True, "privacy_policy": True, "risk_disclaimer": True,
        })
        assert reg.status_code == 201
        headers = {"Authorization": "Bearer " + reg.json()["access_token"]}
        results = await asyncio.gather(*[
            client.post("/api/v1/orders/buy", headers=headers, json={"symbol": "TEST", "quantity": 3})
            for _ in range(2)
        ])
        assert sorted(result.status_code for result in results) == [201, 400]
        balance = await client.get("/api/v1/wallet/balance", headers=headers)
        assert balance.json()["balance_paise"] == 20000
