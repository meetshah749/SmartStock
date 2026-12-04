from typing import Any

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth_throttle import throttle
from app.core.security import (
    get_current_active_user,
)
from app.database.session import get_async_db
from app.models.users import User
from app.schemas.auth import (
    ForgotPasswordRequest,
    RefreshTokenRequest,
    ResendVerificationRequest,
    ResetPasswordRequest,
    TokenResponse,
    UserLogin,
    UserOut,
    UserRegister,
    VerifyEmailRequest,
)
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(throttle("register", 10, 3600))],
)
async def register(
    user_in: UserRegister,
    request: Request,
    db: AsyncSession = Depends(get_async_db),
) -> Any:
    return await auth_service.register(user_in=user_in, request=request, db=db)


@router.post(
    "/login", response_model=TokenResponse, dependencies=[Depends(throttle("login", 20, 60))]
)
async def login(
    credentials: UserLogin,
    db: AsyncSession = Depends(get_async_db),
) -> Any:
    return await auth_service.login(credentials=credentials, db=db)


@router.get("/me", response_model=UserOut)
async def get_current_user_me(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
) -> Any:
    return await auth_service.get_current_user_me(current_user=current_user, db=db)


@router.post(
    "/refresh", response_model=TokenResponse, dependencies=[Depends(throttle("refresh", 60, 60))]
)
async def refresh_token(
    req: RefreshTokenRequest,
    db: AsyncSession = Depends(get_async_db),
) -> Any:
    return await auth_service.refresh_token(req=req, db=db)


@router.post("/logout", status_code=status.HTTP_200_OK)
async def logout(
    req: RefreshTokenRequest,
    db: AsyncSession = Depends(get_async_db),
) -> Any:
    return await auth_service.logout(req=req, db=db)


@router.post(
    "/verify-email",
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(throttle("verify", 10, 600))],
)
async def verify_email(
    req: VerifyEmailRequest,
    db: AsyncSession = Depends(get_async_db),
) -> Any:
    return await auth_service.verify_email(req=req, db=db)


@router.post(
    "/resend-verification",
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(throttle("resend", 5, 3600))],
)
async def resend_verification(
    req: ResendVerificationRequest,
    db: AsyncSession = Depends(get_async_db),
) -> Any:
    return await auth_service.resend_verification(req=req, db=db)


@router.post(
    "/forgot-password",
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(throttle("forgot", 5, 3600))],
)
async def forgot_password(
    req: ForgotPasswordRequest,
    db: AsyncSession = Depends(get_async_db),
) -> Any:
    return await auth_service.forgot_password(req=req, db=db)


@router.post(
    "/reset-password",
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(throttle("reset", 10, 600))],
)
async def reset_password(
    req: ResetPasswordRequest,
    db: AsyncSession = Depends(get_async_db),
) -> Any:
    return await auth_service.reset_password(req=req, db=db)
