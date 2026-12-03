import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from app.main import app
from app.core.config import settings
from tests.conftest import TestSessionLocal
from app.models.users import User
from app.models.wallets import Wallet, WalletLedger
from app.models.trading import Portfolio, Holding, Order


@pytest.mark.asyncio
async def test_virtual_trading_lifecycle():
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        email = "virtualtrader@smartstock.ai"
        password = "TradeSecurePass123!"

        # 1. Register User (gets auto ₹500.00 wallet)
        reg_res = await ac.post(
            f"{settings.API_V1_STR}/auth/register",
            json={
                "email": email,
                "password": password,
                "full_name": "Virtual Trader",
                "terms_of_service": True,
                "privacy_policy": True,
                "risk_disclaimer": True,
            },
        )
        assert reg_res.status_code == 201
        token = reg_res.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # 2. Check Wallet Balance
        bal_res = await ac.get(f"{settings.API_V1_STR}/wallet/balance", headers=headers)
        assert bal_res.status_code == 200
        assert bal_res.json()["balance_paise"] == 50000
        assert bal_res.json()["balance_rupees"] == 500.0

        # 3. Attempt Buy Order exceeding balance -> expect 400
        overbuy_res = await ac.post(
            f"{settings.API_V1_STR}/orders/buy",
            headers=headers,
            json={"symbol": "RELIANCE", "quantity": 10},  # Exceeds ₹500
        )
        assert overbuy_res.status_code == 400
        assert "Insufficient virtual wallet balance" in overbuy_res.json()["detail"]

        # 4. Execute valid Virtual Buy of TATASTEEL
        buy_res = await ac.post(
            f"{settings.API_V1_STR}/orders/buy",
            headers=headers,
            json={"symbol": "TATASTEEL", "quantity": 2},
        )
        assert buy_res.status_code == 201
        buy_data = buy_res.json()
        assert buy_data["symbol"] == "TATASTEEL"
        assert buy_data["order_type"] == "BUY"
        assert buy_data["status"] == "FILLED"
        assert buy_data["quantity"] == 2
        assert buy_data["is_virtual"] is True

        buy_amount_paise = buy_data["total_amount_paise"]
        expected_bal_after_buy = 50000 - buy_amount_paise

        # Wallet balance should reflect deducted amount
        bal_after_buy = await ac.get(f"{settings.API_V1_STR}/wallet/balance", headers=headers)
        assert bal_after_buy.status_code == 200
        assert bal_after_buy.json()["balance_paise"] == expected_bal_after_buy
        assert bal_after_buy.json()["balance_rupees"] == round(expected_bal_after_buy / 100.0, 2)

        # 5. Check Portfolio Holdings
        hold_res = await ac.get(f"{settings.API_V1_STR}/portfolio/holdings", headers=headers)
        assert hold_res.status_code == 200
        holdings = hold_res.json()
        assert len(holdings) == 1
        assert holdings[0]["symbol"] == "TATASTEEL"
        assert holdings[0]["quantity"] == 2

        # 6. Execute Partial Virtual Sell (sell 1 share)
        sell_res = await ac.post(
            f"{settings.API_V1_STR}/orders/sell",
            headers=headers,
            json={"symbol": "TATASTEEL", "quantity": 1},
        )
        assert sell_res.status_code == 201
        sell_data = sell_res.json()
        assert sell_data["order_type"] == "SELL"
        assert sell_data["quantity"] == 1
        sell_amount_paise = sell_data["total_amount_paise"]

        # Holdings should now have 1 share
        hold_after_sell = await ac.get(f"{settings.API_V1_STR}/portfolio/holdings", headers=headers)
        assert hold_after_sell.status_code == 200
        assert len(hold_after_sell.json()) == 1
        assert hold_after_sell.json()[0]["quantity"] == 1

        # 7. Sell remaining 1 share -> holding removed
        sell_all_res = await ac.post(
            f"{settings.API_V1_STR}/orders/sell",
            headers=headers,
            json={"symbol": "TATASTEEL", "quantity": 1},
        )
        assert sell_all_res.status_code == 201

        hold_empty = await ac.get(f"{settings.API_V1_STR}/portfolio/holdings", headers=headers)
        assert hold_empty.status_code == 200
        assert len(hold_empty.json()) == 0

        # 8. Verify Ledger entries (DEMO_CREDIT, VIRTUAL_BUY, VIRTUAL_SELL, VIRTUAL_SELL)
        ledger_res = await ac.get(f"{settings.API_V1_STR}/wallet/ledger", headers=headers)
        assert ledger_res.status_code == 200
        ledger = ledger_res.json()
        assert len(ledger) == 4


@pytest.mark.asyncio
async def test_failed_orders_validation():
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        email = "failedorders@smartstock.ai"
        reg_res = await ac.post(
            f"{settings.API_V1_STR}/auth/register",
            json={
                "email": email,
                "password": "Password123!",
                "full_name": "Failed Order Tester",
                "terms_of_service": True,
                "privacy_policy": True,
                "risk_disclaimer": True,
            },
        )
        token = reg_res.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # 1. Invalid stock symbol
        bad_sym = await ac.post(
            f"{settings.API_V1_STR}/orders/buy",
            headers=headers,
            json={"symbol": "NONEXISTENT_XYZ", "quantity": 1},
        )
        assert bad_sym.status_code == 404

        # 2. Sell stock not owned
        sell_unowned = await ac.post(
            f"{settings.API_V1_STR}/orders/sell",
            headers=headers,
            json={"symbol": "TATASTEEL", "quantity": 1},
        )
        assert sell_unowned.status_code == 400
        assert "do not own" in sell_unowned.json()["detail"].lower()

        # 3. Buy 1 share then attempt to sell 5 shares
        await ac.post(
            f"{settings.API_V1_STR}/orders/buy",
            headers=headers,
            json={"symbol": "TATASTEEL", "quantity": 1},
        )
        oversell = await ac.post(
            f"{settings.API_V1_STR}/orders/sell",
            headers=headers,
            json={"symbol": "TATASTEEL", "quantity": 5},
        )
        assert oversell.status_code == 400
        assert "Insufficient holdings" in oversell.json()["detail"]


@pytest.mark.asyncio
async def test_two_user_isolation():
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        # Register User A
        res_a = await ac.post(
            f"{settings.API_V1_STR}/auth/register",
            json={
                "email": "user_a@smartstock.ai",
                "password": "Password123!",
                "full_name": "User Alpha",
                "terms_of_service": True,
                "privacy_policy": True,
                "risk_disclaimer": True,
            },
        )
        token_a = res_a.json()["access_token"]
        headers_a = {"Authorization": f"Bearer {token_a}"}

        # Register User B
        res_b = await ac.post(
            f"{settings.API_V1_STR}/auth/register",
            json={
                "email": "user_b@smartstock.ai",
                "password": "Password123!",
                "full_name": "User Beta",
                "terms_of_service": True,
                "privacy_policy": True,
                "risk_disclaimer": True,
            },
        )
        token_b = res_b.json()["access_token"]
        headers_b = {"Authorization": f"Bearer {token_b}"}

        # User A buys 2 shares of TATASTEEL
        buy_a = await ac.post(
            f"{settings.API_V1_STR}/orders/buy",
            headers=headers_a,
            json={"symbol": "TATASTEEL", "quantity": 2},
        )
        assert buy_a.status_code == 201
        amount_invested_rupees = buy_a.json()["total_amount_rupees"]

        # Check User A portfolio
        port_a = await ac.get(f"{settings.API_V1_STR}/portfolio", headers=headers_a)
        assert port_a.json()["holdings_count"] == 1
        assert port_a.json()["total_invested_rupees"] == round(amount_invested_rupees, 2)

        # Check User B portfolio -> completely isolated, 0 holdings
        port_b = await ac.get(f"{settings.API_V1_STR}/portfolio", headers=headers_b)
        assert port_b.json()["holdings_count"] == 0
        assert port_b.json()["total_invested_rupees"] == 0.0
        assert port_b.json()["wallet_balance_rupees"] == 500.0

        # Check User B holdings -> empty list
        hold_b = await ac.get(f"{settings.API_V1_STR}/portfolio/holdings", headers=headers_b)
        assert len(hold_b.json()) == 0

        # Check User B orders -> empty list
        orders_b = await ac.get(f"{settings.API_V1_STR}/orders", headers=headers_b)
        assert len(orders_b.json()) == 0

        # Check User B ledger -> only 1 initial DEMO_CREDIT entry
        ledger_b = await ac.get(f"{settings.API_V1_STR}/wallet/ledger", headers=headers_b)
        assert len(ledger_b.json()) == 1


@pytest.mark.asyncio
async def test_backend_restart_persistence():
    """Verify that committed data in SQLite persists across backend sessions/restarts."""
    test_email = "restart_persistence@smartstock.ai"
    test_password = "PersistentPass123!"

    # Session 1: Register and buy stock
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac1:
        reg_res = await ac1.post(
            f"{settings.API_V1_STR}/auth/register",
            json={
                "email": test_email,
                "password": test_password,
                "full_name": "Persistent Trader",
                "terms_of_service": True,
                "privacy_policy": True,
                "risk_disclaimer": True,
            },
        )
        assert reg_res.status_code == 201
        token = reg_res.json()["access_token"]
        user_id = reg_res.json()["user"]["id"]

        buy_res = await ac1.post(
            f"{settings.API_V1_STR}/orders/buy",
            headers={"Authorization": f"Bearer {token}"},
            json={"symbol": "TATASTEEL", "quantity": 1},
        )
        assert buy_res.status_code == 201
        buy_paise = buy_res.json()["total_amount_paise"]
        expected_balance = 50000 - buy_paise

    # Simulate backend restart: Query SQLite directly through a fresh session
    async with TestSessionLocal() as db_session:
        # Verify User persists
        user = await db_session.get(User, user_id)
        assert user is not None
        assert user.email == test_email

        # Verify Wallet balance persisted
        wallet_stmt = select(Wallet).where(Wallet.user_id == user_id)
        wallet = (await db_session.execute(wallet_stmt)).scalar_one()
        assert wallet.balance_paise == expected_balance

        # Verify Order persisted
        order_stmt = select(Order).where(Order.user_id == user_id)
        order = (await db_session.execute(order_stmt)).scalar_one()
        assert order.symbol == "TATASTEEL"
        assert order.status == "FILLED"

        # Verify Holding persisted
        port_stmt = select(Portfolio).where(Portfolio.user_id == user_id)
        portfolio = (await db_session.execute(port_stmt)).scalar_one()
        hold_stmt = select(Holding).where(Holding.portfolio_id == portfolio.id)
        holding = (await db_session.execute(hold_stmt)).scalar_one()
        assert holding.symbol == "TATASTEEL"
        assert holding.quantity == 1

        # Verify Ledger persisted (DEMO_CREDIT + VIRTUAL_BUY)
        ledger_stmt = select(WalletLedger).where(WalletLedger.wallet_id == wallet.id)
        ledger_entries = (await db_session.execute(ledger_stmt)).scalars().all()
        assert len(ledger_entries) == 2

    # Session 2 (post-restart client): Login with same credentials and fetch /auth/me & portfolio
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac2:
        login_res = await ac2.post(
            f"{settings.API_V1_STR}/auth/login",
            json={"email": test_email, "password": test_password},
        )
        assert login_res.status_code == 200
        new_token = login_res.json()["access_token"]
        assert login_res.json()["user"]["wallet_balance_paise"] == expected_balance

        me_res = await ac2.get(
            f"{settings.API_V1_STR}/auth/me",
            headers={"Authorization": f"Bearer {new_token}"},
        )
        assert me_res.status_code == 200
        assert me_res.json()["wallet_balance_paise"] == expected_balance

        hold_res = await ac2.get(
            f"{settings.API_V1_STR}/portfolio/holdings",
            headers={"Authorization": f"Bearer {new_token}"},
        )
        assert hold_res.status_code == 200
        assert len(hold_res.json()) == 1
        assert hold_res.json()[0]["symbol"] == "TATASTEEL"
