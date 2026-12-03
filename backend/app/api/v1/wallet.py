from typing import Any, List

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_current_active_user
from app.database.session import get_async_db
from app.models.users import User
from app.schemas.trading import WalletLedgerOut
from app.services import wallet_service

router = APIRouter(prefix="/wallet", tags=["Wallet & Ledger Accounting"])


@router.get("/balance")
async def get_wallet_balance(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
) -> Any:
    return await wallet_service.get_wallet_balance(current_user=current_user, db=db)


@router.get("/ledger", response_model=List[WalletLedgerOut])
async def get_wallet_ledger(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
) -> Any:
    return await wallet_service.get_wallet_ledger(current_user=current_user, db=db)
