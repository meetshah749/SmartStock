"""Explicit private virtual-limit evaluation. No unattended broker execution."""

from datetime import timezone

from fastapi import HTTPException
from sqlalchemy import func, select

from app.models.simulation import (
    EquitySnapshot,
    HoldingIdentity,
    LimitIntent,
    SimulationFeeSchedule,
)
from app.models.trading import Holding, Portfolio
from app.schemas.trading import OrderCreate
from app.services import trading_policy as policy
from app.services import trading_service as trading
from app.services.research_service import resolve_instrument


async def update_fees(db, user, payload):
    await trading.lock_wallet(db, user.id)
    row = await db.scalar(
        select(SimulationFeeSchedule).where(SimulationFeeSchedule.user_id == user.id)
    )
    if row is None:
        row = SimulationFeeSchedule(user_id=user.id, version=1, **payload.model_dump())
        db.add(row)
    else:
        row.version += 1
        row.flat_paise, row.basis_points = payload.flat_paise, payload.basis_points
    await db.flush()
    result = await policy.fee_schedule(db, user.id)
    await db.commit()
    return result


def created_at(row):
    return (
        row.created_at.replace(tzinfo=timezone.utc)
        if row.created_at.tzinfo is None
        else row.created_at.astimezone(timezone.utc)
    )


def serialize_intent(row):
    result = {
        field: getattr(row, field)
        for field in [
            "id",
            "instrument_id",
            "symbol",
            "side",
            "quantity",
            "limit_price_paise",
            "reserved_paise",
            "fee_schedule",
            "status",
            "order_id",
            "created_at",
        ]
    }
    result["created_at"] = created_at(row)
    return result


async def list_intents(db, user):
    rows = (
        await db.scalars(
            select(LimitIntent)
            .where(LimitIntent.user_id == user.id)
            .order_by(LimitIntent.created_at.desc())
            .limit(100)
        )
    ).all()
    return [serialize_intent(row) for row in rows]


async def create_intent(db, user, payload):
    wallet = await trading.lock_wallet(db, user.id)
    symbol = payload.symbol.strip().upper()
    if (
        symbol.endswith(".BO")
        and payload.exchange != "BSE"
        or symbol.endswith(".NS")
        and payload.exchange != "NSE"
    ):
        raise HTTPException(422, "Symbol suffix and exchange must agree")
    symbol = symbol.removesuffix(".NS").removesuffix(".BO") + (
        ".BO" if payload.exchange == "BSE" else ""
    )
    existing = await db.scalar(
        select(LimitIntent).where(
            LimitIntent.user_id == user.id, LimitIntent.client_key == payload.client_key
        )
    )
    if existing:
        if (existing.symbol, existing.side, existing.quantity, existing.limit_price_paise) != (
            symbol,
            payload.side,
            payload.quantity,
            payload.limit_price_paise,
        ):
            raise HTTPException(409, "Client key already identifies another limit intent")
        return serialize_intent(existing)
    count = await db.scalar(
        select(func.count())
        .select_from(LimitIntent)
        .where(LimitIntent.user_id == user.id, LimitIntent.status == "PENDING")
    )
    if count >= 50:
        raise HTTPException(409, "Maximum 50 pending intents per account")
    instrument = await resolve_instrument(db, payload.symbol, payload.exchange)
    schedule = await policy.fee_schedule(db, user.id)
    notional = payload.limit_price_paise * payload.quantity
    reserve = notional + policy.fee_paise(notional, schedule) if payload.side == "BUY" else 0
    if payload.side == "BUY":
        if wallet.balance_paise - await policy.reserved_cash(db, user.id) < reserve:
            raise HTTPException(
                400, "Insufficient unreserved cash for this limit intent and its charges"
            )
    else:
        shares = await db.scalar(
            select(Holding.quantity)
            .join(Portfolio, Holding.portfolio_id == Portfolio.id)
            .where(Portfolio.user_id == user.id, Holding.symbol == symbol)
        )
        if (shares or 0) - await policy.reserved_shares(db, user.id, symbol) < payload.quantity:
            raise HTTPException(400, "Insufficient unreserved shares for this limit intent")
        if policy.fee_paise(notional, schedule) > notional:
            raise HTTPException(400, "Simulation charges exceed limit sale proceeds")
    row = LimitIntent(
        user_id=user.id,
        instrument_id=instrument.id,
        symbol=symbol,
        side=payload.side,
        quantity=payload.quantity,
        limit_price_paise=payload.limit_price_paise,
        reserved_paise=reserve,
        fee_schedule=schedule,
        client_key=payload.client_key,
        status="PENDING",
    )
    db.add(row)
    await db.commit()
    return serialize_intent(row)


async def owned_intent(db, user, intent_id):
    row = await db.scalar(
        select(LimitIntent).where(LimitIntent.id == intent_id, LimitIntent.user_id == user.id)
    )
    if row is None:
        raise HTTPException(404, "Limit intent not found")
    return row


async def cancel_intent(db, user, intent_id):
    await trading.lock_wallet(db, user.id)
    row = await owned_intent(db, user, intent_id)
    if row.status == "FILLED":
        raise HTTPException(409, "Filled intents cannot be cancelled")
    row.status = "CANCELLED"
    await db.commit()
    return serialize_intent(row)


async def evaluate_intent(db, user, intent_id):
    await trading.lock_wallet(db, user.id)
    row = await owned_intent(db, user, intent_id)
    if row.status != "PENDING":
        return {
            "intent": serialize_intent(row),
            "notice": "Intent is already terminal; no execution repeated.",
        }
    quote = await trading.market_provider.get_stock_quote(row.symbol)
    if not quote:
        raise HTTPException(503, "Execution quote unavailable; intent remains pending")
    policy.validate_execution_quote(quote)
    if policy.trading_symbol(quote) != row.symbol:
        raise HTTPException(503, "Execution quote identity does not match the limit intent")
    price = trading.execution_price_paise(quote)
    if (
        row.side == "BUY"
        and price > row.limit_price_paise
        or row.side == "SELL"
        and price < row.limit_price_paise
    ):
        return {
            "intent": serialize_intent(row),
            "notice": "Limit has not crossed; reservation retained.",
        }
    # Release only this reservation within the same transaction as the fill. Any
    # later error rolls this state and all accounting back to PENDING.
    row.status = "FILLED"
    await db.flush()
    execute = trading.buy_virtual_shares if row.side == "BUY" else trading.sell_virtual_shares
    filled = await execute(
        OrderCreate(symbol=row.symbol, quantity=row.quantity),
        user,
        db,
        commit=False,
        quote_override=quote,
        schedule_override=row.fee_schedule,
    )
    row.order_id = filled.id
    await db.commit()
    return {
        "intent": serialize_intent(row),
        "order": filled,
        "notice": "Virtual limit intent filled once at the observed quote; no broker order.",
    }


async def save_equity_snapshot(db, user, *, commit=True):
    from app.services.portfolio_service import valuation_quote

    wallet = await trading.lock_wallet(db, user.id)
    count = await db.scalar(
        select(func.count()).select_from(EquitySnapshot).where(EquitySnapshot.user_id == user.id)
    )
    if count >= 1000:
        raise HTTPException(409, "Maximum 1000 equity observations per account")
    portfolio = await db.scalar(select(Portfolio).where(Portfolio.user_id == user.id))
    holdings = (
        (await db.scalars(select(Holding).where(Holding.portfolio_id == portfolio.id))).all()
        if portfolio
        else []
    )
    positions = []
    for holding in holdings:
        quote, price = await valuation_quote(holding.symbol)
        policy.validate_execution_quote(quote)
        positions.append(
            {
                "symbol": holding.symbol,
                "quantity": holding.quantity,
                "price_paise": price,
                "value_paise": price * holding.quantity,
                "cost_basis_paise": holding.total_invested_paise,
                "source": quote.get("source"),
                "data_status": quote.get("data_status", "UNKNOWN"),
                "quote_timestamp": quote.get("timestamp"),
            }
        )
    value = sum(position["value_paise"] for position in positions)
    row = EquitySnapshot(
        user_id=user.id,
        data={
            "cash_paise": wallet.balance_paise,
            "reserved_paise": await policy.reserved_cash(db, user.id),
            "positions": positions,
            "holdings_value_paise": value,
            "equity_paise": value + wallet.balance_paise,
            "cost_basis_paise": sum(position["cost_basis_paise"] for position in positions),
            "realized_pnl_paise": portfolio.realized_pnl_paise if portfolio else 0,
            "methodology": "Immutable current equity observation. Includes reserved cash. Not a cash-flow-adjusted historical return or closing-price series.",
        },
    )
    db.add(row)
    if commit:
        await db.commit()
    else:
        await db.flush()
    return {"id": row.id, "created_at": created_at(row), **row.data}


async def list_equity_snapshots(db, user):
    rows = (
        await db.scalars(
            select(EquitySnapshot)
            .where(EquitySnapshot.user_id == user.id)
            .order_by(EquitySnapshot.created_at.desc())
            .limit(100)
        )
    ).all()
    return [{"id": row.id, "created_at": created_at(row), **row.data} for row in rows]


async def resolve_holding_identity(db, user, holding_id, payload):
    await trading.lock_wallet(db, user.id)
    holding = await db.scalar(
        select(Holding)
        .join(Portfolio, Holding.portfolio_id == Portfolio.id)
        .where(Holding.id == holding_id, Portfolio.user_id == user.id)
    )
    if holding is None:
        raise HTTPException(404, "Holding not found")
    if holding.symbol.removesuffix(".NS").removesuffix(
        ".BO"
    ) != payload.symbol.strip().upper().removesuffix(".NS").removesuffix(".BO"):
        raise HTTPException(422, "Canonical identity must retain the holding's original ticker")
    instrument = await resolve_instrument(db, payload.symbol, payload.exchange)
    binding = await db.scalar(
        select(HoldingIdentity).where(HoldingIdentity.holding_id == holding.id)
    )
    if binding:
        if binding.instrument_id != instrument.id:
            raise HTTPException(409, "Holding already has a different confirmed canonical identity")
        return {"instrument_id": binding.instrument_id, "status": "CANONICAL"}
    pending = await db.scalar(
        select(LimitIntent.id).where(
            LimitIntent.user_id == user.id,
            LimitIntent.symbol == holding.symbol,
            LimitIntent.status == "PENDING",
        )
    )
    if pending:
        raise HTTPException(
            409, "Cancel pending intents before confirming a legacy holding's venue"
        )
    symbol = instrument.symbol + (".BO" if instrument.exchange == "BSE" else "")
    conflict = await db.scalar(
        select(Holding.id).where(
            Holding.portfolio_id == holding.portfolio_id,
            Holding.symbol == symbol,
            Holding.id != holding.id,
        )
    )
    if conflict:
        raise HTTPException(
            409, "Another position already uses this identity; manual reconciliation is required"
        )
    holding.symbol = symbol
    db.add(
        HoldingIdentity(
            holding_id=holding.id, portfolio_id=holding.portfolio_id, instrument_id=instrument.id
        )
    )
    await db.commit()
    return {"instrument_id": instrument.id, "status": "CANONICAL"}
