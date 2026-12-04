from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_current_active_user
from app.database.session import get_async_db
from app.models.users import User
from app.schemas.research import ArticleImport, StatementImport
from app.services import (
    document_service,
    intelligence_service,
    prediction_service,
    research_service,
)

router = APIRouter(prefix="/research", tags=["Sourced research"])


@router.post("/{symbol}/sync-news")
async def sync_news(
    symbol: str,
    exchange: Literal["NSE", "BSE"] = "NSE",
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    from app.integrations.marketaux import synchronize
    from app.services.research_service import resolve_instrument

    instrument = await resolve_instrument(db, symbol, exchange)
    return await synchronize(db, user, instrument.symbol, exchange)


@router.get("/{symbol}/shareholding")
async def shareholding(
    symbol: str,
    exchange: Literal["NSE", "BSE"] = "NSE",
    as_of: datetime | None = None,
    include_fixtures: bool = False,
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    return await document_service.shareholdings(db, user, symbol, exchange, as_of, include_fixtures)


@router.post("/statements", status_code=201)
async def import_statement(
    payload: StatementImport,
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    return await research_service.import_statement(db, user, payload)


@router.post("/articles", status_code=201)
async def import_article(
    payload: ArticleImport,
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    return await intelligence_service.import_article(db, user, payload)


@router.get("/{symbol}/statements")
async def statements(
    symbol: str,
    exchange: Literal["NSE", "BSE"] = "NSE",
    as_of: datetime | None = None,
    scope: Literal["consolidated", "standalone"] = "consolidated",
    include_fixtures: bool = False,
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    return await research_service.statements(
        db, user, symbol, exchange, as_of, scope, include_fixtures
    )


@router.get("/{symbol}/news")
async def news(
    symbol: str,
    exchange: Literal["NSE", "BSE"] = "NSE",
    include_fixtures: bool = False,
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    return {
        "articles": await intelligence_service.news(db, user, symbol, exchange, include_fixtures),
        "notice": "Authorized user imports, not an activated live news feed",
    }


@router.get("/{symbol}/intelligence")
async def intelligence(
    symbol: str,
    exchange: Literal["NSE", "BSE"] = "NSE",
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    return await intelligence_service.intelligence(db, user, symbol, exchange)


@router.get("/{symbol}/prediction")
async def prediction(
    symbol: str, horizon: int = Query(5), user: User = Depends(get_current_active_user)
):
    if horizon not in (1, 5, 20):
        raise HTTPException(422, "Horizon must be 1, 5 or 20 trading sessions")
    return await prediction_service.prediction(symbol, horizon)


@router.get("/{symbol}/peers")
async def peers(symbol: str, limit: int = Query(6, ge=1, le=10)):
    return await research_service.peers(symbol, limit)
