from typing import Any

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_current_active_user
from app.database.session import get_async_db
from app.models.users import User
from app.schemas.auth import OnboardingCreate, OnboardingOut
from app.services import onboarding_service

router = APIRouter(prefix="/onboarding", tags=["Onboarding"])


@router.post("", response_model=OnboardingOut, status_code=status.HTTP_201_CREATED)
async def record_onboarding_answers(
    answers: OnboardingCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
) -> Any:
    # 1. Server-side risk evaluation
    return await onboarding_service.record_onboarding_answers(
        answers=answers, current_user=current_user, db=db
    )


@router.get("", response_model=OnboardingOut)
async def get_onboarding_status(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
) -> Any:
    return await onboarding_service.get_onboarding_status(current_user=current_user, db=db)
