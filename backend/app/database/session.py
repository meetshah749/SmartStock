from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from starlette.exceptions import HTTPException

from app.core.config import settings
from app.core.logging import logger

# Async Engine for FastAPI async endpoints
async_engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,
    future=True,
)

AsyncSessionLocal = async_sessionmaker(
    bind=async_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


async def get_async_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception as e:
            # Request validation and insufficient funds are expected rollbacks,
            # not database faults. Do not log exception payloads containing user
            # data, bound SQL values or Unicode unsupported by a host console.
            if not isinstance(e, HTTPException):
                logger.error("Database session aborted after %s", type(e).__name__)
            await session.rollback()
            raise
        finally:
            await session.close()
