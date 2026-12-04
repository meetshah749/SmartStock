"""Exact simulation charges and reservations, shared by every execution path."""

from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.core.config import settings
from app.models.simulation import ExecutionSnapshot, LimitIntent, SimulationFeeSchedule
from app.models.watchlists import Instrument


async def fee_schedule(db, user_id):
    row = await db.scalar(
        select(SimulationFeeSchedule).where(SimulationFeeSchedule.user_id == user_id)
    )
    return {
        "version": row.version if row else 0,
        "flat_paise": row.flat_paise if row else 0,
        "basis_points": row.basis_points if row else 0,
        "methodology": "User-defined simulation charges; not a broker or statutory tax schedule. HALF_UP per fill.",
    }


def fee_paise(notional, schedule):
    # Integer arithmetic implements HALF_UP without float conversion, even for
    # notionals above the exact IEEE-754 integer range.
    return schedule["flat_paise"] + (notional * schedule["basis_points"] + 5000) // 10000


async def reserved_cash(db, user_id):
    return int(
        await db.scalar(
            select(func.coalesce(func.sum(LimitIntent.reserved_paise), 0)).where(
                LimitIntent.user_id == user_id,
                LimitIntent.status == "PENDING",
                LimitIntent.side == "BUY",
            )
        )
    )


async def reserved_shares(db, user_id, symbol):
    return int(
        await db.scalar(
            select(func.coalesce(func.sum(LimitIntent.quantity), 0)).where(
                LimitIntent.user_id == user_id,
                LimitIntent.status == "PENDING",
                LimitIntent.side == "SELL",
                LimitIntent.symbol == symbol,
            )
        )
    )


def validate_execution_quote(quote, expected_symbol=None):
    if expected_symbol is not None:
        requested = expected_symbol.strip().upper().removesuffix(".NS")
        if trading_symbol(quote) != requested:
            raise HTTPException(
                503, "Execution quote identity does not match the requested instrument"
            )
    status = quote.get("data_status")
    if (
        status == "DEVELOPMENT DATA"
        and settings.MARKET_DATA_PROVIDER == "benchmark_fixture"
        and settings.ENVIRONMENT != "production"
    ):
        return
    if (
        status not in {"LIVE", "DELAYED", "SNAPSHOT"}
        or not quote.get("source")
        or quote.get("currency") != "INR"
        or quote.get("exchange") not in {"NSE", "BSE"}
    ):
        raise HTTPException(
            503, "A sourced execution quote is unavailable; no substitute price was used"
        )
    try:
        stamp = datetime.fromisoformat(str(quote.get("timestamp")).replace("Z", "+00:00"))
        if (
            stamp.tzinfo is None
            or not -60 <= (datetime.now(timezone.utc) - stamp).total_seconds() <= 900
        ):
            raise ValueError()
    except (TypeError, ValueError):
        raise HTTPException(
            503, "Execution requires an exchange-timestamped quote no older than 15 minutes"
        )


def trading_symbol(quote):
    raw = quote.get("symbol")
    if not isinstance(raw, str) or not raw.strip():
        raise HTTPException(503, "Execution quote instrument identity is unavailable")
    raw = raw.strip().upper()
    if (
        raw.endswith(".BO")
        and quote.get("exchange") != "BSE"
        or raw.endswith(".NS")
        and quote.get("exchange") != "NSE"
    ):
        raise HTTPException(503, "Execution quote symbol and venue disagree")
    symbol = raw.removesuffix(".NS").removesuffix(".BO")
    return symbol + (".BO" if quote.get("exchange") == "BSE" else "")


async def canonical_quote_instrument(db, quote):
    exchange = quote.get("exchange")
    if exchange not in {"NSE", "BSE"}:
        return None  # Legacy data is never assigned an invented venue.
    symbol = quote["symbol"].strip().upper().removesuffix(".NS").removesuffix(".BO")
    stmt = select(Instrument).where(Instrument.exchange == exchange, Instrument.symbol == symbol)
    existing = await db.scalar(stmt)
    if existing:
        return existing.id
    try:
        async with db.begin_nested():
            row = Instrument(
                exchange=exchange,
                symbol=symbol,
                company_name=quote.get("company_name") or symbol,
                provider_key=quote.get("provider_instrument_key"),
                metadata_source=quote.get("source") or "Execution quote; source unknown",
            )
            db.add(row)
            await db.flush()
            return row.id
    except IntegrityError:
        return (await db.scalar(stmt)).id


async def execution_snapshot(db, order, quote, schedule, fee, cash_delta):
    row = ExecutionSnapshot(
        order_id=order.id,
        instrument_id=await canonical_quote_instrument(db, quote),
        fee_paise=fee,
        cash_delta_paise=cash_delta,
        fee_schedule=dict(schedule),
        provenance={
            "source": quote.get("source"),
            "data_status": quote.get("data_status", "UNKNOWN"),
            "quote_timestamp": quote.get("timestamp"),
            "exchange": quote.get("exchange"),
            "currency": quote.get("currency"),
            "provider_instrument_key": quote.get("provider_instrument_key"),
        },
    )
    db.add(row)
    await db.flush()
    return row


def snapshot_fields(row):
    return (
        {}
        if row is None
        else {
            "fee_paise": row.fee_paise,
            "cash_delta_paise": row.cash_delta_paise,
            "fee_schedule": row.fee_schedule,
            "provenance": row.provenance,
            "instrument_id": row.instrument_id,
        }
    )
