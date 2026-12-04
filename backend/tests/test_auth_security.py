import pytest
from httpx import ASGITransport, AsyncClient
from pydantic import ValidationError
from sqlalchemy import select
from app.main import app
from app.core.config import settings, Settings
from app.models.auth_tokens import PasswordResetToken
from tests.conftest import TestSessionLocal


@pytest.mark.asyncio
async def test_production_recovery_hides_tokens_and_reset_revokes_refresh(monkeypatch):
    monkeypatch.setattr(settings, "ENVIRONMENT", "production")
    monkeypatch.setattr(settings, "DEBUG", False)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        reg = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "recovery@example.com",
                "password": "Password123!",
                "full_name": "Recovery User",
                "terms_of_service": True,
                "privacy_policy": True,
                "risk_disclaimer": True,
            },
        )
        assert reg.status_code == 201
        assert reg.json()["dev_verification_code"] is None
        assert reg.json()["dev_verification_token"] is None
        refresh = reg.json()["refresh_token"]
        resend = await client.post(
            "/api/v1/auth/resend-verification", json={"email": "recovery@example.com"}
        )
        assert resend.json()["dev_verification_code"] is None
        forgot = await client.post(
            "/api/v1/auth/forgot-password", json={"email": "recovery@example.com"}
        )
        assert forgot.json()["dev_reset_token"] is None
        async with TestSessionLocal() as db:
            reset = (await db.execute(select(PasswordResetToken))).scalar_one()
            token = reset.token
        response = await client.post(
            "/api/v1/auth/reset-password", json={"token": token, "new_password": "NewPassword123!"}
        )
        assert response.status_code == 200
        assert (
            await client.get(
                "/api/v1/auth/me", headers={"Authorization": "Bearer " + reg.json()["access_token"]}
            )
        ).status_code == 401
        assert (
            await client.post("/api/v1/auth/refresh", json={"refresh_token": refresh})
        ).status_code == 401
        assert (
            await client.post(
                "/api/v1/auth/reset-password",
                json={"token": token, "new_password": "OtherPassword123!"},
            )
        ).status_code == 400


def test_production_rejects_default_secret():
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            ENVIRONMENT="production",
            DEBUG=False,
            SECRET_KEY="development-secret-key-must-be-changed-in-production-32bytes",
        )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "name,password",
    [("  ", "Password123!"), ("Valid Name", "a" * 73), ("Valid Name", "\u754c" * 25)],
)
async def test_registration_validation(name, password):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "validation@example.com",
                "password": password,
                "full_name": name,
                "terms_of_service": True,
                "privacy_policy": True,
                "risk_disclaimer": True,
            },
        )
        assert response.status_code == 422


@pytest.mark.asyncio
async def test_refresh_token_can_only_be_rotated_once_concurrently():
    import asyncio

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        reg = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "rotation@example.com",
                "password": "Password123!",
                "full_name": "Rotation User",
                "terms_of_service": True,
                "privacy_policy": True,
                "risk_disclaimer": True,
            },
        )
        assert reg.status_code == 201
        payload = {"refresh_token": reg.json()["refresh_token"]}
        results = await asyncio.gather(
            *[client.post("/api/v1/auth/refresh", json=payload) for _ in range(2)]
        )
        assert sorted(result.status_code for result in results) == [200, 401]
        assert (
            await client.get(
                "/api/v1/auth/me", headers={"Authorization": "Bearer " + reg.json()["access_token"]}
            )
        ).status_code == 401
        rotated = next(result.json() for result in results if result.status_code == 200)
        assert (
            await client.get(
                "/api/v1/auth/me", headers={"Authorization": "Bearer " + rotated["access_token"]}
            )
        ).status_code == 200
        assert (
            await client.post(
                "/api/v1/auth/logout", json={"refresh_token": rotated["refresh_token"]}
            )
        ).status_code == 200
        assert (
            await client.get(
                "/api/v1/auth/me", headers={"Authorization": "Bearer " + rotated["access_token"]}
            )
        ).status_code == 401
