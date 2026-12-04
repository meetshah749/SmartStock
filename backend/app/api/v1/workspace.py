from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_current_active_user
from app.database.session import get_async_db
from app.models.research import Notification, NotificationPreference, PriceAlert, SavedScreen
from app.models.users import User
from app.models.watchlists import Instrument
from app.schemas.research import AlertInput, PreferenceInput, SavedScreenInput, ScreenFilters
from app.services import alert_service, screener_service

router = APIRouter(prefix="/workspace", tags=["Screener, alerts and notifications"])


async def owned(db, model, user, row_id):
    row = await db.scalar(select(model).where(model.id == row_id, model.user_id == user.id))
    if row is None:
        raise HTTPException(404, "Resource not found")
    return row


@router.post("/screener")
async def screen(
    payload: ScreenFilters,
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    return await screener_service.screen(payload, db, user)


@router.get("/compare")
async def compare(
    symbols: str = Query(min_length=3, max_length=500),
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    return await screener_service.compare(symbols.split(","), db, user)


@router.get("/screens")
async def screens(
    user: User = Depends(get_current_active_user), db: AsyncSession = Depends(get_async_db)
):
    rows = (
        await db.scalars(
            select(SavedScreen)
            .where(SavedScreen.user_id == user.id)
            .order_by(SavedScreen.created_at.desc())
            .limit(30)
        )
    ).all()
    return [{"id": row.id, "name": row.name, "filters": row.filters} for row in rows]


@router.post("/screens", status_code=201)
async def save_screen(
    payload: SavedScreenInput,
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    return await screener_service.save_screen(db, user, payload)


@router.delete("/screens/{row_id}", status_code=204)
async def delete_screen(
    row_id: str,
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    await db.delete(await owned(db, SavedScreen, user, row_id))
    await db.commit()
    return Response(status_code=204)


@router.get("/alerts")
async def alerts(
    user: User = Depends(get_current_active_user), db: AsyncSession = Depends(get_async_db)
):
    rows = (
        await db.execute(
            select(PriceAlert, Instrument)
            .join(Instrument, PriceAlert.instrument_id == Instrument.id)
            .where(PriceAlert.user_id == user.id)
            .limit(50)
        )
    ).all()
    return [
        {
            "id": row.id,
            "symbol": item.symbol,
            "exchange": item.exchange,
            "instrument_id": item.id,
            "direction": row.direction,
            "metric": row.metric,
            "threshold": row.threshold_paise / 100,
            "enabled": row.enabled,
            "last_quote_timestamp": row.last_quote_timestamp,
            "baseline_set": row.last_condition is not None,
        }
        for row, item in rows
    ]


@router.post("/alerts", status_code=201)
async def create_alert(
    payload: AlertInput,
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    return await alert_service.create(db, user, payload)


@router.delete("/alerts/{row_id}", status_code=204)
async def delete_alert(
    row_id: str,
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    row = await owned(db, PriceAlert, user, row_id)
    # Explicit deletion works even where SQLite FK cascades are not enabled.
    from sqlalchemy import delete

    await db.execute(
        delete(Notification).where(Notification.alert_id == row.id, Notification.user_id == user.id)
    )
    await db.delete(row)
    await db.commit()
    return Response(status_code=204)


@router.post("/alerts/evaluate")
async def evaluate(
    user: User = Depends(get_current_active_user), db: AsyncSession = Depends(get_async_db)
):
    return await alert_service.evaluate_alerts(db, user)


@router.get("/preferences")
async def preferences(
    user: User = Depends(get_current_active_user), db: AsyncSession = Depends(get_async_db)
):
    row = await db.scalar(
        select(NotificationPreference).where(NotificationPreference.user_id == user.id)
    )
    return {"in_app": row.in_app if row else True, "email": row.email if row else False}


@router.put("/preferences")
async def save_preferences(
    payload: PreferenceInput,
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    row = await db.scalar(
        select(NotificationPreference).where(NotificationPreference.user_id == user.id)
    )
    if row is None:
        row = NotificationPreference(user_id=user.id)
        db.add(row)
    row.in_app, row.email = payload.in_app, payload.email
    await db.commit()
    return payload


@router.get("/notifications")
async def notifications(
    user: User = Depends(get_current_active_user), db: AsyncSession = Depends(get_async_db)
):
    rows = (
        await db.scalars(
            select(Notification)
            .where(Notification.user_id == user.id)
            .order_by(Notification.created_at.desc())
            .limit(100)
        )
    ).all()
    return [
        {
            "id": row.id,
            "message": row.message,
            "seen": row.seen,
            "created_at": row.created_at,
            "email_status": row.email_status,
        }
        for row in rows
    ]


@router.patch("/notifications/{row_id}/seen")
async def mark_seen(
    row_id: str,
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    row = await owned(db, Notification, user, row_id)
    row.seen = True
    await db.commit()
    return {"seen": True}


@router.post("/notifications/deliver")
async def deliver(
    user: User = Depends(get_current_active_user), db: AsyncSession = Depends(get_async_db)
):
    return await alert_service.deliver(db, user)
