"""Opt-in isolated PostgreSQL migration/locking acceptance; never selects a user DB."""
import asyncio
import os
import subprocess
import sys
from pathlib import Path
from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import create_engine, insert, select
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.database.session import get_async_db
from app.main import app
from app.models.users import User
from app.models.wallets import Wallet
from tests.test_financial_integrity import account


@pytest.mark.asyncio
async def test_postgresql_additive_migrations_and_concurrent_accounting():
    configured = os.environ.get("SMARTSTOCK_TEST_POSTGRES_URL")
    if not configured:
        pytest.skip("Isolated PostgreSQL acceptance URL is not configured")
    import psycopg2
    from psycopg2 import sql

    url = make_url(configured)
    database = "smartstock_acceptance_" + uuid4().hex
    control = psycopg2.connect(host=url.host, port=url.port, user=url.username, password=url.password, dbname=url.database)
    control.autocommit = True
    with control.cursor() as cursor:
        cursor.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(database)))
    sync_url = url.set(drivername="postgresql+psycopg2", database=database)
    async_url = url.set(drivername="postgresql+asyncpg", database=database)
    env = {**os.environ, "DATABASE_URL_SYNC": sync_url.render_as_string(hide_password=False), "DATABASE_URL": async_url.render_as_string(hide_password=False)}

    def migrate(*arguments):
        result = subprocess.run([sys.executable, "-m", "alembic", *arguments], cwd=Path(__file__).resolve().parents[1], env=env, capture_output=True, text=True, timeout=90)
        assert result.returncode == 0, "Isolated PostgreSQL Alembic " + " ".join(arguments) + " failed"

    engine = None
    previous = app.dependency_overrides.get(get_async_db)
    try:
        migrate("upgrade", "e6b8a2531c55")
        sync_engine = create_engine(sync_url)
        sentinel_user, sentinel_wallet = str(uuid4()), str(uuid4())
        from datetime import datetime, timezone
        stamp = datetime.now(timezone.utc)
        with sync_engine.begin() as conn:
            conn.execute(insert(User).values(id=sentinel_user, email="preservation@example.com", hashed_password="explicit-test-only", full_name="Preserved PostgreSQL fixture", is_active=True, is_verified=False, is_admin=False, created_at=stamp, updated_at=stamp))
            conn.execute(insert(Wallet).values(id=sentinel_wallet, user_id=sentinel_user, balance_paise=12345, currency="INR", created_at=stamp, updated_at=stamp))
        migrate("upgrade", "head")
        with sync_engine.connect() as conn:
            assert conn.scalar(select(Wallet.balance_paise).where(Wallet.id == sentinel_wallet)) == 12345
        sync_engine.dispose()
        engine = create_async_engine(async_url, poolclass=NullPool)
        sessions = async_sessionmaker(engine, expire_on_commit=False)
        async def dependency():
            async with sessions() as db:
                try:
                    yield db
                except Exception:
                    await db.rollback()
                    raise
        app.dependency_overrides[get_async_db] = dependency
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            owner = await account(client, "postgres-owner@example.com")
            keyed = owner | {"Idempotency-Key": "postgres-exact-fill"}
            results = await asyncio.gather(*[client.post("/api/v1/orders/buy", headers=keyed, json={"symbol": "TATASTEEL", "quantity": 2}) for _ in range(4)])
            assert [response.status_code for response in results] == [201] * 4
            assert len({response.json()["id"] for response in results}) == 1
            competing = await asyncio.gather(*[client.post("/api/v1/orders/limits", headers=owner, json={"symbol": "TATASTEEL", "side": "BUY", "quantity": 1, "limit_price_paise": 16000, "client_key": f"postgres-limit-{i}"}) for i in range(2)])
            assert sorted(response.status_code for response in competing) == [201, 400]
            balance = (await client.get("/api/v1/wallet/balance", headers=owner)).json()
            assert (balance["balance_paise"], balance["reserved_paise"], balance["available_paise"]) == (19000, 16000, 3000)
            assert len((await client.get("/api/v1/orders", headers=owner)).json()) == 1
        await engine.dispose()
        engine = None
        migrate("check")
        migrate("downgrade", "e6b8a2531c55")
        migrate("upgrade", "head")
        sync_engine = create_engine(sync_url)
        with sync_engine.connect() as conn:
            assert conn.scalar(select(Wallet.balance_paise).where(Wallet.id == sentinel_wallet)) == 12345
        sync_engine.dispose()
        migrate("check")
    finally:
        if previous is None: app.dependency_overrides.pop(get_async_db, None)
        else: app.dependency_overrides[get_async_db] = previous
        if engine is not None: await engine.dispose()
        with control.cursor() as cursor:
            cursor.execute(sql.SQL("DROP DATABASE {} WITH (FORCE)").format(sql.Identifier(database)))
        control.close()
