from typing import Any, List

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_current_active_user
from app.database.session import get_async_db
from app.models.users import User
from app.schemas.research import InstrumentInput
from app.schemas.trading import HoldingOut, PaperResetInput, PortfolioSummaryOut
from app.services import (
    performance_service,
    portfolio_risk_service,
    portfolio_service,
    simulation_service,
)
from app.services.paper_reset_service import reset

router = APIRouter(prefix="/portfolio", tags=["Portfolio & Holdings"])


@router.post("/reset")
async def reset_paper_account(
    payload: PaperResetInput,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    return await reset(db, current_user, payload)


@router.post("/holdings/{holding_id}/identity")
async def resolve_identity(
    holding_id: str,
    payload: InstrumentInput,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    return await simulation_service.resolve_holding_identity(db, current_user, holding_id, payload)


@router.get("/performance")
async def performance(
    current_user: User = Depends(get_current_active_user), db: AsyncSession = Depends(get_async_db)
):
    return await performance_service.performance(db, current_user)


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
