from typing import Any, List

from fastapi import APIRouter, Depends, Header, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_current_active_user
from app.database.session import get_async_db
from app.models.users import User
from app.schemas.trading import LimitIntentInput, OrderCreate, OrderOut, SimulationFeesInput
from app.services import simulation_service, trading_policy, trading_service

router = APIRouter(prefix="/orders", tags=["Virtual Trading Engine"])


@router.get("/fees")
async def fees(
    current_user: User = Depends(get_current_active_user), db: AsyncSession = Depends(get_async_db)
):
    return await trading_policy.fee_schedule(db, current_user.id)


@router.put("/fees")
async def update_fees(
    payload: SimulationFeesInput,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    return await simulation_service.update_fees(db, current_user, payload)


@router.get("/limits")
async def limits(
    current_user: User = Depends(get_current_active_user), db: AsyncSession = Depends(get_async_db)
):
    return await simulation_service.list_intents(db, current_user)


@router.post("/limits", status_code=201)
async def create_limit(
    payload: LimitIntentInput,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    return await simulation_service.create_intent(db, current_user, payload)


@router.post("/limits/{intent_id}/cancel")
async def cancel_limit(
    intent_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    return await simulation_service.cancel_intent(db, current_user, intent_id)


@router.post("/limits/{intent_id}/evaluate")
async def evaluate_limit(
    intent_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    return await simulation_service.evaluate_intent(db, current_user, intent_id)


@router.post("/buy", response_model=OrderOut, status_code=status.HTTP_201_CREATED)
async def buy_virtual_shares(
    order_in: OrderCreate,
    idempotency_key: str | None = Header(
        default=None, min_length=1, max_length=100, pattern=r"^[\x21-\x7e]+$"
    ),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
) -> Any:
    # 1. Fetch current market quote
    return await trading_service.execute_order(
        "BUY", order_in=order_in, current_user=current_user, db=db, idempotency_key=idempotency_key
    )


@router.post("/sell", response_model=OrderOut, status_code=status.HTTP_201_CREATED)
async def sell_virtual_shares(
    order_in: OrderCreate,
    idempotency_key: str | None = Header(
        default=None, min_length=1, max_length=100, pattern=r"^[\x21-\x7e]+$"
    ),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
) -> Any:
    # 1. Fetch quote
    return await trading_service.execute_order(
        "SELL", order_in=order_in, current_user=current_user, db=db, idempotency_key=idempotency_key
    )


@router.get("", response_model=List[OrderOut])
async def list_user_orders(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
) -> Any:
    return await trading_service.list_user_orders(current_user=current_user, db=db)
