import os
import secrets
import tempfile
from pathlib import Path
from typing import AsyncGenerator
import pytest_asyncio
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

# Configure before application imports instantiate settings and provider singletons.
os.environ["MARKET_DATA_PROVIDER"] = "benchmark_fixture"
os.environ["MARKET_DATA_USAGE"] = "private"
os.environ["REDIS_URL"] = "redis://127.0.0.1:1/0"
os.environ["SMTP_HOST"] = ""
os.environ["AI_API_KEY"] = ""
os.environ["MARKETAUX_API_KEY"] = ""
os.environ["FMP_API_KEY"] = ""
os.environ["FINBERT_MODEL_PATH"] = ""
os.environ["PREDICTION_ARTIFACT_DIR"] = ""
os.environ["DEBUG"] = "false"
os.environ["SECRET_KEY"] = secrets.token_urlsafe(48)

import app.database.session as session_module
from app.database.base import Base
from app.database.session import get_async_db
from app.main import app as fastapi_app
from app.core.config import settings
import app.models  # noqa: F401 -- register ORM tables and relationships

# Ensure deterministic benchmark market data is used during automated test runs
settings.MARKET_DATA_PROVIDER = "benchmark_fixture"

# Dedicated temporary test database path — NEVER touches development database
TEST_DB_FILE = Path(tempfile.gettempdir()) / f"smartstock_test_{os.getpid()}.db"
TEST_DATABASE_URL = f"sqlite+aiosqlite:///{TEST_DB_FILE.as_posix()}"

test_engine = create_async_engine(TEST_DATABASE_URL, echo=False)
TestSessionLocal = async_sessionmaker(
    bind=test_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


async def override_get_async_db() -> AsyncGenerator[AsyncSession, None]:
    async with TestSessionLocal() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


@pytest_asyncio.fixture(autouse=True, scope="function")
async def setup_test_db(monkeypatch):
    """Setup and teardown a completely isolated temporary database for each test."""
    fastapi_app.dependency_overrides[get_async_db] = override_get_async_db
    monkeypatch.setattr(session_module, "AsyncSessionLocal", TestSessionLocal)

    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield

    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture(scope="session", loop_scope="session", autouse=True)
async def cleanup_test_db_file():
    """Cleanup temporary test sqlite file on test session finish."""
    yield
    await test_engine.dispose()
    if TEST_DB_FILE.exists():
        try:
            TEST_DB_FILE.unlink()
        except Exception:
            pass
