import pytest
from httpx import ASGITransport, AsyncClient
from app.main import app
from app.core.config import settings


@pytest.mark.asyncio
async def test_register_login_flow():
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        test_email = "trader@smartstock.ai"
        test_pass = "SecurePass123!"

        # 1. Register new user
        reg_response = await ac.post(
            f"{settings.API_V1_STR}/auth/register",
            json={
                "email": test_email,
                "password": test_pass,
                "full_name": "Demo Trader",
                "terms_of_service": True,
                "privacy_policy": True,
                "risk_disclaimer": True,
            },
        )
        assert reg_response.status_code == 201
        reg_data = reg_response.json()
        assert "access_token" in reg_data
        assert "refresh_token" in reg_data
        assert reg_data["user"]["email"] == test_email
        assert reg_data["user"]["wallet_balance_paise"] == 50000  # ₹500.00
        assert reg_data["user"]["wallet_balance_rupees"] == 500.0

        access_token = reg_data["access_token"]
        refresh_token = reg_data["refresh_token"]

        # 2. Login user
        login_res = await ac.post(
            f"{settings.API_V1_STR}/auth/login",
            json={
                "email": test_email,
                "password": test_pass,
            },
        )
        assert login_res.status_code == 200
        login_data = login_res.json()
        assert "access_token" in login_data
        assert login_data["user"]["wallet_balance_paise"] == 50000

        # 3. Access Protected /auth/me and /users/me endpoints
        auth_me_res = await ac.get(
            f"{settings.API_V1_STR}/auth/me",
            headers={"Authorization": f"Bearer {access_token}"},
        )
        assert auth_me_res.status_code == 200
        assert auth_me_res.json()["email"] == test_email
        assert auth_me_res.json()["wallet_balance_rupees"] == 500.0

        users_me_res = await ac.get(
            f"{settings.API_V1_STR}/users/me",
            headers={"Authorization": f"Bearer {access_token}"},
        )
        assert users_me_res.status_code == 200
        assert users_me_res.json()["email"] == test_email

        # 4. Refresh token rotation
        refresh_res = await ac.post(
            f"{settings.API_V1_STR}/auth/refresh",
            json={"refresh_token": refresh_token},
        )
        assert refresh_res.status_code == 200
        refreshed_data = refresh_res.json()
        assert "access_token" in refreshed_data
        assert refreshed_data["refresh_token"] != refresh_token


@pytest.mark.asyncio
async def test_duplicate_registration_rejected():
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        email = "unique_trader@smartstock.ai"
        payload = {
            "email": email,
            "password": "Password123!",
            "full_name": "Unique Trader",
            "terms_of_service": True,
            "privacy_policy": True,
            "risk_disclaimer": True,
        }

        # First registration succeeds
        res1 = await ac.post(f"{settings.API_V1_STR}/auth/register", json=payload)
        assert res1.status_code == 201

        # Duplicate exact registration returns 409 Conflict
        res2 = await ac.post(f"{settings.API_V1_STR}/auth/register", json=payload)
        assert res2.status_code == 409
        assert "already exists" in res2.json()["detail"]

        # Duplicate with uppercase and whitespace normalized returns 409 Conflict
        payload_cased = {**payload, "email": "  UNIQUE_TRADER@SmartStock.ai  "}
        res3 = await ac.post(f"{settings.API_V1_STR}/auth/register", json=payload_cased)
        assert res3.status_code == 409
        assert "already exists" in res3.json()["detail"]


@pytest.mark.asyncio
async def test_invalid_credentials_rejected():
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        email = "authcheck@smartstock.ai"
        password = "ValidPassword123!"

        await ac.post(
            f"{settings.API_V1_STR}/auth/register",
            json={
                "email": email,
                "password": password,
                "full_name": "Auth Check",
                "terms_of_service": True,
                "privacy_policy": True,
                "risk_disclaimer": True,
            },
        )

        # Wrong password -> 401
        wrong_pass_res = await ac.post(
            f"{settings.API_V1_STR}/auth/login",
            json={"email": email, "password": "WrongPassword999!"},
        )
        assert wrong_pass_res.status_code == 401
        assert "Invalid email or password" in wrong_pass_res.json()["detail"]

        # Nonexistent user -> 401
        nonexistent_res = await ac.post(
            f"{settings.API_V1_STR}/auth/login",
            json={"email": "nonexistent@smartstock.ai", "password": password},
        )
        assert nonexistent_res.status_code == 401
        assert "Invalid email or password" in nonexistent_res.json()["detail"]


@pytest.mark.asyncio
async def test_session_restoration_and_invalid_token():
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        # Invalid Bearer token -> 401
        res = await ac.get(
            f"{settings.API_V1_STR}/auth/me",
            headers={"Authorization": "Bearer invalid_garbage_token"},
        )
        assert res.status_code == 401


@pytest.mark.asyncio
async def test_register_without_consent_fails():
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        res = await ac.post(
            f"{settings.API_V1_STR}/auth/register",
            json={
                "email": "noconsent@smartstock.ai",
                "password": "Password123!",
                "full_name": "No Consent",
                "terms_of_service": False,
                "privacy_policy": True,
                "risk_disclaimer": True,
            },
        )
        assert res.status_code == 400
        assert "accept the Terms of Service" in res.json()["detail"]


@pytest.mark.asyncio
async def test_onboarding_and_profile_persistence():
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        email = "profiletrader@smartstock.ai"
        reg = await ac.post(
            f"{settings.API_V1_STR}/auth/register",
            json={
                "email": email,
                "password": "SecurePass123!",
                "full_name": "Profile Trader",
                "terms_of_service": True,
                "privacy_policy": True,
                "risk_disclaimer": True,
            },
        )
        assert reg.status_code == 201
        token = reg.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # Submit onboarding survey
        onboarding_res = await ac.post(
            f"{settings.API_V1_STR}/onboarding",
            headers=headers,
            json={
                "experience_level": "intermediate",
                "trading_goals": "Wealth Creation & Strategy Practice",
                "risk_tolerance": "medium",
                "investment_horizon": "3-5 Years",
                "investment_style": "GROWTH",
            },
        )
        assert onboarding_res.status_code == 201
        onboarding_data = onboarding_res.json()
        assert onboarding_data["experience_level"] == "intermediate"

        # Verify onboarding status persists
        get_onboarding = await ac.get(f"{settings.API_V1_STR}/onboarding", headers=headers)
        assert get_onboarding.status_code == 200
        assert get_onboarding.json()["experience_level"] == "intermediate"

        # Update profile
        update_res = await ac.put(
            f"{settings.API_V1_STR}/users/me/profile",
            headers=headers,
            json={
                "phone_number": "+91 98765 43210",
                "preferred_market": "NSE",
                "bio": "Experienced virtual trader testing algorithms",
            },
        )
        assert update_res.status_code == 200
        assert update_res.json()["phone_number"] == "+91 98765 43210"

        # Retrieve profile to verify persistence
        profile_res = await ac.get(f"{settings.API_V1_STR}/users/me/profile", headers=headers)
        assert profile_res.status_code == 200
        prof_data = profile_res.json()
        assert prof_data["phone_number"] == "+91 98765 43210"
        assert prof_data["bio"] == "Experienced virtual trader testing algorithms"
