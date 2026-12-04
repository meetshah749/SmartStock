import asyncio

import pytest
from fastapi import HTTPException
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

from app.core.auth_throttle import consume
from app.main import app
from app.models.auth_rate_limits import AuthRateBucket
from tests.conftest import TestSessionLocal


@pytest.mark.asyncio
async def test_shared_counter_atomic_limit_expiry_and_address_isolation():
    async def attempt():
        async with TestSessionLocal() as db:
            try:
                await consume(db, "fixture-address", "fixture", 3, 60, now=100)
                return 200
            except HTTPException as error:
                assert error.headers["Retry-After"] == "20"
                return error.status_code

    assert sorted(await asyncio.gather(*(attempt() for _ in range(5)))) == [200, 200, 200, 429, 429]
    async with TestSessionLocal() as db:
        bucket = await db.scalar(select(AuthRateBucket))
        assert "fixture-address" not in bucket.id
        await consume(db, "other-address", "fixture", 3, 60, now=100)
        await consume(db, "fixture-address", "fixture", 3, 60, now=120)


@pytest.mark.asyncio
async def test_login_limit_is_applied_before_auth_and_cannot_be_bypassed_by_forwarded_ip(monkeypatch):
    from app.core import auth_throttle

    async def frozen_window(*args, **kwargs):
        return await consume(*args, **kwargs, now=100)

    # Keep the21 requests in one fixed window even when the suite crosses a minute.
    monkeypatch.setattr(auth_throttle, "consume", frozen_window)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        for index in range(21):
            response = await client.post(
                "/api/v1/auth/login",
                json={"email": "nonexistent@example.com", "password": "FixturePassword123!"},
                headers={"X-Forwarded-For": f"192.0.2.{index}"},
            )
            assert response.status_code == (401 if index < 20 else 429)
        assert 1 <= int(response.headers["Retry-After"]) <= 60
