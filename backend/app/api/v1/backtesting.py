from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_current_active_user
from app.database.session import get_async_db
from app.models.users import User
from app.schemas.backtesting import BacktestAnalysisRequest, BacktestRequest
from app.services import backtesting_service

router = APIRouter(prefix="/backtesting", tags=["Backtesting Lab"])


@router.get("/strategies")
async def list_strategies(_: User = Depends(get_current_active_user)) -> list[dict[str, Any]]:
    return await backtesting_service.list_strategies(_=_)


@router.post("/run")
async def run_historical_backtest(
    payload: BacktestRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
) -> dict[str, Any]:
    return await backtesting_service.run_historical_backtest(
        payload=payload, current_user=current_user, db=db
    )


@router.post("/analyze")
async def analyze_backtest(
    payload: BacktestAnalysisRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
) -> dict[str, Any]:
    return await backtesting_service.analyze_backtest(
        payload=payload, current_user=current_user, db=db
    )


@router.get("/runs")
async def list_my_backtests(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
) -> list[dict[str, Any]]:
    return await backtesting_service.list_my_backtests(current_user=current_user, db=db)


@router.get("/runs/{backtest_id}")
async def get_my_backtest(
    backtest_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
) -> dict[str, Any]:
    return await backtesting_service.get_my_backtest(
        backtest_id=backtest_id, current_user=current_user, db=db
    )
