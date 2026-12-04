from datetime import datetime, timezone
from decimal import ROUND_HALF_UP, Decimal

from fastapi import HTTPException
from sqlalchemy import func, select, update

from app.models.research import Notification, NotificationPreference, PriceAlert
from app.models.watchlists import Instrument
from app.services.email_service import send_email
from app.services.market_data_service import get_market_provider
from app.services.research_service import resolve_instrument
from app.services.trading_policy import trading_symbol
from app.services.trading_service import execution_price_paise


async def create(db, user, payload):
    count = await db.scalar(
        select(func.count()).select_from(PriceAlert).where(PriceAlert.user_id == user.id)
    )
    if count >= 50:
        raise HTTPException(409, "Maximum 50 alerts per account")
    instrument = await resolve_instrument(db, payload.symbol, payload.exchange)
    row = PriceAlert(
        user_id=user.id,
        instrument_id=instrument.id,
        direction=payload.direction,
        metric=payload.metric,
        threshold_paise=int(
            (payload.threshold * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
        ),
    )
    db.add(row)
    await db.commit()
    return {"id": row.id, "status": "WAITING_FOR_BASELINE"}


async def evaluate_alerts(db, user):
    alerts = (
        await db.scalars(
            select(PriceAlert).where(PriceAlert.user_id == user.id, PriceAlert.enabled == True)
        )
    ).all()
    provider = get_market_provider()
    triggered, unavailable = [], []
    preference = await db.scalar(
        select(NotificationPreference).where(NotificationPreference.user_id == user.id)
    )
    email_enabled = preference is not None and preference.email
    in_app = preference is None or preference.in_app
    for alert in alerts:
        instrument = await db.get(Instrument, alert.instrument_id)
        try:
            symbol = instrument.symbol + (".BO" if instrument.exchange == "BSE" else "")
            quote = await provider.get_stock_quote(symbol)
            if (
                not quote
                or trading_symbol(quote) != symbol
                or quote.get("exchange") != instrument.exchange
                or not quote.get("source")
            ):
                raise ValueError("Quote identity/source does not match this alert")
            stamp = (quote or {}).get("timestamp")
            if (
                not quote
                or not stamp
                or quote.get("currency") != "INR"
                or quote.get("data_status")
                not in {"LIVE", "SNAPSHOT", "DELAYED", "SNAPSHOT_UNVERIFIED_DELAY"}
            ):
                raise ValueError("A sourced current quote is required")
            parsed = datetime.fromisoformat(stamp)
            if (
                parsed.tzinfo is None
                or not -5 <= (datetime.now(timezone.utc) - parsed).total_seconds() <= 900
            ):
                raise ValueError("Quote exceeds the 15-minute alert freshness limit")
            price = execution_price_paise(quote)
            if alert.metric in {"volume", "change_percent"}:
                observed = Decimal(
                    str(quote.get("volume" if alert.metric == "volume" else "change_percent"))
                )
                if not observed.is_finite():
                    raise ValueError("Missing finite alert metric")
                price = int((observed * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
            elif alert.metric == "rsi14":
                from smartstock_ml.technical_indicators import compute_indicators_series

                history = await provider.get_historical_prices(symbol, timeframe="3M")
                if not history or any(
                    row.get("source") != provider.provider_name()
                    or row.get("data_status") != "HISTORICAL"
                    or row.get("adjustment_status") != "PROVIDER_AUTO_ADJUSTED"
                    or row.get("bar_interval") != "1d"
                    for row in history
                ):
                    raise ValueError("RSI alerts require sourced adjusted daily history")
                history_time = datetime.fromisoformat(
                    history[-1]["timestamp"].replace("Z", "+00:00")
                )
                if (
                    history_time.tzinfo is None
                    or not 0
                    <= (datetime.now(timezone.utc) - history_time).total_seconds()
                    <= 7 * 86400
                ):
                    raise ValueError("Technical history is stale or future-dated")
                rsi = compute_indicators_series(history)["latest"]["rsi"]
                if rsi is None:
                    raise ValueError("RSI warmup unavailable")
                price = int(
                    (Decimal(str(rsi)) * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
                )
        except Exception:
            unavailable.append(alert.id)
            continue
        if alert.last_quote_timestamp is not None and datetime.fromisoformat(
            stamp
        ) <= datetime.fromisoformat(alert.last_quote_timestamp):
            continue
        condition = (
            price >= alert.threshold_paise
            if alert.direction == "above"
            else price <= alert.threshold_paise
        )
        # Optimistic atomic state transition prevents parallel evaluators producing duplicates.
        result = await db.execute(
            update(PriceAlert)
            .where(
                PriceAlert.id == alert.id,
                PriceAlert.user_id == user.id,
                PriceAlert.generation == alert.generation,
                PriceAlert.last_quote_timestamp == alert.last_quote_timestamp,
            )
            .values(
                last_condition=condition,
                last_quote_timestamp=stamp,
                generation=PriceAlert.generation + 1,
            )
            .execution_options(synchronize_session=False)
        )
        if result.rowcount == 0:
            continue
        if alert.last_condition is False and condition and (in_app or email_enabled):
            unit = "INR" if alert.metric == "price" else alert.metric
            message = f"{instrument.symbol} ({instrument.exchange}) crossed {alert.direction} {unit} {alert.threshold_paise / 100:.2f}; observed {unit} {price / 100:.2f}. Source: {quote.get('source', provider.provider_name())}; quote {stamp}. Research alert, not an execution."
            row = Notification(
                user_id=user.id,
                alert_id=alert.id,
                generation=alert.generation + 1,
                message=message,
                seen=not in_app,
                email_status="PENDING" if email_enabled else "NOT_REQUESTED",
            )
            db.add(row)
            await db.flush()
            triggered.append(row.id)
    await db.commit()
    return {
        "triggered": triggered,
        "unavailable": unavailable,
        "evaluated": len(alerts),
        "notice": "First observation establishes a baseline; alerts fire only on later crossings. Evaluation requires an explicit request or configured worker.",
    }


async def deliver(db, user):
    preference = await db.scalar(
        select(NotificationPreference).where(NotificationPreference.user_id == user.id)
    )
    if preference is None or not preference.email:
        return {"delivered": 0, "status": "EMAIL_DISABLED"}
    if not user.is_verified:
        return {"delivered": 0, "status": "VERIFIED_EMAIL_REQUIRED"}
    rows = (
        await db.scalars(
            select(Notification)
            .where(
                Notification.user_id == user.id,
                Notification.email_status.in_(["PENDING", "FAILED", "UNAVAILABLE"]),
                Notification.attempts < 3,
            )
            .limit(20)
        )
    ).all()
    delivered = 0
    from app.core.config import settings

    if not settings.SMTP_HOST:
        for row in rows:
            row.email_status = "UNAVAILABLE"
        await db.commit()
        return {"delivered": 0, "status": "SMTP_UNAVAILABLE"}
    for row in rows:
        result = await db.execute(
            update(Notification)
            .where(
                Notification.id == row.id,
                Notification.email_status == row.email_status,
                Notification.attempts == row.attempts,
            )
            .values(email_status="SENDING", attempts=Notification.attempts + 1)
            .execution_options(synchronize_session=False)
        )
        await db.commit()
        if result.rowcount:
            ok = await send_email(user.email, "SmartStock research alert", row.message)
            await db.execute(
                update(Notification)
                .where(Notification.id == row.id)
                .values(email_status="SENT" if ok else "FAILED")
            )
            await db.commit()
            delivered += int(ok)
    return {
        "delivered": delivered,
        "status": "PROCESSED",
        "notice": "Retries are bounded to three attempts. In-flight uncertain SMTP outcomes require operator reconciliation; no exactly-once email claim.",
    }
