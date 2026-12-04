from typing import Any, List

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_current_active_user
from app.database.session import get_async_db
from app.models.users import User
from app.schemas.trading import HoldingOut, PortfolioSummaryOut
from app.services import portfolio_risk_service, portfolio_service, simulation_service

router = APIRouter(prefix="/portfolio", tags=["Portfolio & Holdings"])


@router.get("/snapshots")
async def snapshots(
    current_user: User = Depends(get_current_active_user), db: AsyncSession = Depends(get_async_db)
):
    return await simulation_service.list_equity_snapshots(db, current_user)


@router.post("/snapshots", status_code=201)
async def save_snapshot(
    current_user: User = Depends(get_current_active_user), db: AsyncSession = Depends(get_async_db)
):
    return await simulation_service.save_equity_snapshot(db, current_user)


@router.get("/risk")
async def risk(
    current_user: User = Depends(get_current_active_user), db: AsyncSession = Depends(get_async_db)
):
    return await portfolio_risk_service.risk(db, current_user)


@router.get("", response_model=PortfolioSummaryOut)
async def get_portfolio_summary(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
) -> Any:
    # 1. Fetch User Wallet Balance
    return await portfolio_service.get_portfolio_summary(current_user=current_user, db=db)


@router.get("/holdings", response_model=List[HoldingOut])
async def get_portfolio_holdings(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
) -> Any:
    return await portfolio_service.get_portfolio_holdings(current_user=current_user, db=db)
