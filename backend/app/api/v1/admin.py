from typing import Any, List

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_current_admin_user
from app.database.session import get_async_db
from app.models.users import User
from app.schemas.admin import AdminUserOut, SystemAnalyticsOut, SystemOrderOut, WalletAdjustRequest
from app.services import admin_service

router = APIRouter(prefix="/admin", tags=["Admin Controls"])


@router.get("/analytics", response_model=SystemAnalyticsOut)
async def get_system_analytics(
    admin: User = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_async_db),
) -> Any:
    return await admin_service.get_system_analytics(admin=admin, db=db)


@router.get("/users", response_model=List[AdminUserOut])
async def list_all_users(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    admin: User = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_async_db),
) -> Any:
    return await admin_service.list_all_users(skip=skip, limit=limit, admin=admin, db=db)


@router.post("/users/{user_id}/toggle-active")
async def toggle_user_active_status(
    user_id: str,
    admin: User = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_async_db),
) -> Any:
    return await admin_service.toggle_user_active_status(user_id=user_id, admin=admin, db=db)


@router.post("/users/{user_id}/toggle-admin")
async def toggle_user_admin_privilege(
    user_id: str,
    admin: User = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_async_db),
) -> Any:
    return await admin_service.toggle_user_admin_privilege(user_id=user_id, admin=admin, db=db)


@router.post("/users/{user_id}/adjust-wallet")
async def adjust_user_wallet_balance(
    user_id: str,
    payload: WalletAdjustRequest,
    admin: User = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_async_db),
) -> Any:
    return await admin_service.adjust_user_wallet_balance(
        user_id=user_id, payload=payload, admin=admin, db=db
    )


@router.get("/orders", response_model=List[SystemOrderOut])
async def list_system_orders(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    admin: User = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_async_db),
) -> Any:
    return await admin_service.list_system_orders(skip=skip, limit=limit, admin=admin, db=db)
