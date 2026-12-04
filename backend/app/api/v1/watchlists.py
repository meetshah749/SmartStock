from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_current_active_user
from app.database.session import get_async_db
from app.models.users import User
from app.schemas.watchlists import WatchlistInput, WatchlistMemberInput, WatchlistOut
from app.services import watchlist_service as service

router = APIRouter(prefix="/watchlists", tags=["Watchlists"])


@router.get("", response_model=list[WatchlistOut])
async def lists(
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0, le=10000),
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    return await service.list_watchlists(db, user.id, limit, offset)


@router.post("", response_model=WatchlistOut, status_code=201)
async def create(
    payload: WatchlistInput,
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    return await service.create_watchlist(db, user.id, payload.name)


@router.get("/{list_id}", response_model=WatchlistOut)
async def detail(
    list_id: str,
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    return await service.owned(db, user.id, list_id)


@router.patch("/{list_id}", response_model=WatchlistOut)
async def rename(
    list_id: str,
    payload: WatchlistInput,
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    return await service.rename_watchlist(db, user.id, list_id, payload.name)


@router.delete("/{list_id}", status_code=204)
async def delete(
    list_id: str,
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    await service.delete_watchlist(db, user.id, list_id)
    return Response(status_code=204)


@router.post("/{list_id}/items", response_model=WatchlistOut)
async def add(
    list_id: str,
    payload: WatchlistMemberInput,
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    return await service.add_member(db, user.id, list_id, payload)


@router.delete("/{list_id}/items/{member_id}", status_code=204)
async def remove(
    list_id: str,
    member_id: str,
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    await service.remove_member(db, user.id, list_id, member_id)
    return Response(status_code=204)
