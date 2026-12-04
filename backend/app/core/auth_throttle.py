"""Shared fixed-window auth limits. Client-forwarded addresses are never trusted."""

import hashlib
import hmac
import time

from fastapi import Depends, HTTPException, Request
from sqlalchemy import delete
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.database.session import get_async_db
from app.models.auth_rate_limits import AuthRateBucket


async def consume(db, address, action, limit, seconds, *, now=None):
    now = int(time.time()) if now is None else int(now)
    window = now // seconds
    key = hmac.new(
        settings.SECRET_KEY.encode(), f"{address}:{action}:{window}".encode(), hashlib.sha256
    ).hexdigest()[:32]
    end = (window + 1) * seconds
    dialect = db.get_bind().dialect.name
    insert = (
        sqlite_insert if dialect == "sqlite" else pg_insert if dialect == "postgresql" else None
    )
    if insert is None:
        raise HTTPException(503, "Authentication rate-limit storage unavailable")
    await db.execute(delete(AuthRateBucket).where(AuthRateBucket.window_end <= now))
    statement = insert(AuthRateBucket).values(id=key, count=1, window_end=end)
    statement = statement.on_conflict_do_update(
        index_elements=["id"], set_={"count": AuthRateBucket.count + 1}
    ).returning(AuthRateBucket.count)
    count = (await db.execute(statement)).scalar_one()
    await db.commit()
    if count > limit:
        raise HTTPException(
            429,
            "Too many authentication attempts; try again later",
            headers={"Retry-After": str(max(1, end - now))},
        )


def throttle(action, limit, seconds):
    async def dependency(request: Request, db: AsyncSession = Depends(get_async_db)):
        address = request.client.host if request.client else "unknown"
        await consume(db, address, action, limit, seconds)

    return dependency
