from typing import Any, Dict

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import get_async_db
from app.schemas.health import HealthCheckResponse
from app.services import health_service

router = APIRouter(tags=["Health"])


@router.get(
    "/health",
    response_model=HealthCheckResponse,
    status_code=status.HTTP_200_OK,
    summary="System Health Check Endpoint",
    description="Validates status of FastAPI application, PostgreSQL database connectivity, and Redis cache.",
)
async def check_health(db: AsyncSession = Depends(get_async_db)) -> Dict[str, Any]:
    return await health_service.check_health(db=db)
