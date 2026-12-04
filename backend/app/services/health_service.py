"""Health service: data access and application behavior."""

from datetime import datetime, timezone
from typing import Any, Dict

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.logging import logger
from app.schemas.health import ComponentStatus


async def check_health(db: AsyncSession) -> Dict[str, Any]:
    components = {}
    overall_healthy = True

    # 1. Database Check
    try:
        result = await db.execute(text("SELECT 1"))
        if result.scalar() == 1:
            components["database"] = ComponentStatus(
                status="healthy",
                details="PostgreSQL/Database connection responsive",
            )
        else:
            components["database"] = ComponentStatus(
                status="degraded",
                details="Database query returned unexpected result",
            )
            overall_healthy = False
    except Exception as e:
        overall_healthy = False
        logger.warning("Health check DB warning: %s", type(e).__name__)
        components["database"] = ComponentStatus(
            status="degraded",
            details="Database connectivity unavailable; no fallback data was selected",
        )

    # 2. Redis Check
    try:
        import redis.asyncio as aioredis

        r = aioredis.from_url(settings.REDIS_URL, socket_timeout=1.0)
        try:
            await r.ping()
        finally:
            await r.aclose()
        components["redis"] = ComponentStatus(
            status="healthy",
            details="Redis cache ping successful",
        )
    except Exception:
        components["redis"] = ComponentStatus(
            status="unconfigured",
            details="Optional Redis cache is unavailable; no credentials are disclosed",
        )

    # 3. Market Data Service Check
    from app.services.market_data_service import get_market_provider

    provider = get_market_provider()
    reason = getattr(provider, "disabled_reason", lambda: None)()
    fixture = settings.MARKET_DATA_PROVIDER == "benchmark_fixture"
    components["market_data_provider"] = ComponentStatus(
        status="unconfigured"
        if reason
        else "development_data"
        if fixture
        else "configured_not_live_verified",
        details=reason
        or (
            "Explicit DEVELOPMENT DATA; no live-provider acceptance"
            if fixture
            else f"Selected provider: {settings.MARKET_DATA_PROVIDER}; live acceptance is separate"
        ),
    )

    return {
        "status": "healthy" if overall_healthy else "degraded",
        "app_name": settings.PROJECT_NAME,
        "environment": settings.ENVIRONMENT,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "components": components,
    }
