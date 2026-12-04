from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_current_active_user
from app.database.session import get_async_db
from app.models.users import User
from app.schemas.auth import UserOut, UserProfileOut, UserProfileUpdate
from app.services import profile_service

router = APIRouter(prefix="/users", tags=["Users & Profile"])


@router.get("/me/consents")
async def consents(
    current_user: User = Depends(get_current_active_user), db: AsyncSession = Depends(get_async_db)
):
    return await profile_service.consents(db, current_user)


@router.get("/me", response_model=UserOut)
async def get_current_user_profile(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
) -> Any:
    # Fetch wallet balance
    return await profile_service.get_current_user_profile(current_user=current_user, db=db)


@router.get("/me/profile", response_model=UserProfileOut)
async def get_profile_details(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
) -> Any:
    return await profile_service.get_profile_details(current_user=current_user, db=db)


@router.put("/me/profile", response_model=UserProfileOut)
async def update_profile_details(
    update_data: UserProfileUpdate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
) -> Any:
    return await profile_service.update_profile_details(
        update_data=update_data, current_user=current_user, db=db
    )
