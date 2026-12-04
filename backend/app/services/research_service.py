"""Owned, publication-aware research imports; never a fabricated market feed."""

import hashlib
import json
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.core.config import settings
from app.market.equity_universe import INDIAN_EQUITY_UNIVERSE
from app.models.research import StatementSnapshot
from app.models.watchlists import Instrument
from app.services.market_data_service import get_market_provider
from smartstock_ml.fundamentals import (
    Statement,
    available_as_of,
    margins,
    return_on_average_equity,
    year_over_year,
)


def private_import():
    if settings.MARKET_DATA_USAGE != "private" or settings.ENVIRONMENT == "production":
        raise HTTPException(403, "Research imports are restricted to private local use")


async def lookup_instrument(db, symbol, exchange="NSE"):
    raw = symbol.strip().upper()
    if (raw.endswith(".BO") and exchange != "BSE") or (raw.endswith(".NS") and exchange != "NSE"):
        raise HTTPException(422, "Symbol suffix and exchange must agree")
    return await db.scalar(
        select(Instrument).where(
            Instrument.symbol == raw.removesuffix(".NS").removesuffix(".BO"),
            Instrument.exchange == exchange,
        )
    )


async def resolve_instrument(db, symbol, exchange="NSE"):
    raw = symbol.strip().upper()
    if (raw.endswith(".BO") and exchange != "BSE") or (raw.endswith(".NS") and exchange != "NSE"):
        raise HTTPException(422, "Symbol suffix and exchange must agree")
    symbol = raw.removesuffix(".NS").removesuffix(".BO")
    existing = await db.scalar(
        select(Instrument).where(Instrument.symbol == symbol, Instrument.exchange == exchange)
    )
    if existing:
        return existing
    info = INDIAN_EQUITY_UNIVERSE.get(symbol) if exchange == "NSE" else None
    source = "Curated research directory; listing activity unverified"
    if info is None:
        info = await get_market_provider().get_company_info(
            symbol + (".BO" if exchange == "BSE" else ".NS")
        )
        source = (info or {}).get("source", "Selected provider metadata")
    if not info:
        raise HTTPException(404, "Instrument metadata unavailable")
    item = Instrument(
        symbol=symbol,
        exchange=exchange,
        company_name=info.get("company_name") or info.get("name") or symbol,
        isin=info.get("isin"),
        provider_key=info.get("provider_instrument_key"),
        metadata_source=source,
    )
    try:
        async with db.begin_nested():
            db.add(item)
            await db.flush()
    except IntegrityError:
        item = await db.scalar(
            select(Instrument).where(Instrument.symbol == symbol, Instrument.exchange == exchange)
        )
        if item is None:
            raise HTTPException(409, "Instrument registration conflicted; retry") from None
    return item


def statement_record(data):
    return Statement(
        instrument_id=data["instrument_id"],
        kind=data["kind"],
        period_type=data["period_type"],
        period_start=date.fromisoformat(data["period_start"]),
        period_end=date.fromisoformat(data["period_end"]),
        published_at=datetime.fromisoformat(data["published_at"]),
        currency=data["currency"],
        scale=Decimal(data["scale"]),
        scope=data["scope"],
        provider=data["provider"],
        source_url=data["source_url"],
        version=data["version"],
        values=data["values"],
    )


async def import_statement(db, user, payload):
    private_import()
    instrument = await resolve_instrument(db, payload.symbol, payload.exchange)
    data = payload.model_dump(
        mode="json", exclude={"rights_confirmed", "symbol", "exchange", "is_fixture"}
    )
    data["instrument_id"] = instrument.id
    try:
        record = statement_record(data)
        if record.published_at > datetime.now(timezone.utc):
            raise ValueError("Publication cannot be in the future")
    except (ValueError, TypeError) as error:
        raise HTTPException(422, str(error)) from None
    digest = hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()
    existing = await db.scalar(
        select(StatementSnapshot).where(
            StatementSnapshot.user_id == user.id,
            StatementSnapshot.instrument_id == instrument.id,
            StatementSnapshot.digest == digest,
        )
    )
    if existing:
        if existing.is_fixture != payload.is_fixture:
            raise HTTPException(
                409, "Fixture classification of an immutable import cannot be changed"
            )
        return {"id": existing.id, "duplicate": True}
    count = await db.scalar(
        select(func.count())
        .select_from(StatementSnapshot)
        .where(
            StatementSnapshot.user_id == user.id, StatementSnapshot.instrument_id == instrument.id
        )
    )
    if count >= 500:
        raise HTTPException(409, "Maximum 500 statement snapshots per instrument/account")
    row = StatementSnapshot(
        user_id=user.id,
        instrument_id=instrument.id,
        digest=digest,
        data=data,
        is_fixture=payload.is_fixture,
    )
    try:
        async with db.begin_nested():
            db.add(row)
            await db.flush()
    except IntegrityError:
        existing = await db.scalar(
            select(StatementSnapshot).where(
                StatementSnapshot.user_id == user.id,
                StatementSnapshot.instrument_id == instrument.id,
                StatementSnapshot.digest == digest,
            )
        )
        if existing is None:
            raise HTTPException(409, "Statement import conflict; retry") from None
        await db.commit()
        return {"id": existing.id, "duplicate": True}
    await db.commit()
    return {"id": row.id, "duplicate": False, "instrument_id": instrument.id}


async def statements(
    db, user, symbol, exchange="NSE", as_of=None, scope="consolidated", include_fixtures=False
):
    as_of = as_of or datetime.now(timezone.utc)
    if as_of.tzinfo is None:
        raise HTTPException(422, "As-of timestamp requires a timezone")
    instrument = await lookup_instrument(db, symbol, exchange)
    if instrument is None:
        return {
            "instrument_id": None,
            "symbol": symbol,
            "exchange": exchange,
            "as_of": as_of.isoformat(),
            "statements": [],
            "status": "UNAVAILABLE",
            "notice": "No authorized statement imports for this instrument",
        }
    rows = (
        await db.scalars(
            select(StatementSnapshot)
            .where(
                StatementSnapshot.user_id == user.id,
                StatementSnapshot.instrument_id == instrument.id,
            )
            .order_by(StatementSnapshot.created_at)
            .limit(500)
        )
    ).all()
    rows = [
        row
        for row in rows
        if row.data["scope"] == scope and (include_fixtures or not row.is_fixture)
    ]
    try:
        selected = available_as_of([statement_record(row.data) for row in rows], as_of)
    except ValueError as error:
        raise HTTPException(409, str(error)) from None
    result = []
    for item in selected:
        snapshot = next(row for row in rows if statement_record(row.data) == item)
        metrics = margins(item) if item.kind == "income" else {}
        if item.kind == "income":
            closing = next(
                (
                    row
                    for row in selected
                    if row.kind == "balance_sheet"
                    and row.period_end == item.period_end
                    and row.currency == item.currency
                ),
                None,
            )
            opening = next(
                (
                    row
                    for row in selected
                    if row.kind == "balance_sheet"
                    and row.period_end == item.period_start - timedelta(days=1)
                    and row.currency == item.currency
                ),
                None,
            )
            metrics["period_return_on_average_equity_percent"] = return_on_average_equity(
                item.amount("net_income"),
                opening.amount("total_equity") if opening else None,
                closing.amount("total_equity") if closing else None,
            )
        for previous in selected:
            if previous.period_end >= item.period_end:
                continue
            try:
                growth = year_over_year(item, previous, "revenue")
                metrics["revenue_yoy_percent"] = growth
            except ValueError:
                continue
        result.append(
            {
                "id": snapshot.id,
                **snapshot.data,
                "is_fixture": snapshot.is_fixture,
                "amounts": {
                    key: str(item.amount(key)) if item.amount(key) is not None else None
                    for key in item.values
                },
                "metrics": {
                    key: str(value) if value is not None else None for key, value in metrics.items()
                },
            }
        )
    await db.commit()
    return {
        "instrument_id": instrument.id,
        "symbol": instrument.symbol,
        "exchange": instrument.exchange,
        "as_of": as_of.isoformat(),
        "statements": result,
        "status": "USER_IMPORTED" if result else "UNAVAILABLE",
        "notice": "User-authorized source imports; not an activated licensed statement feed. Missing values are not estimates.",
    }


async def peers(symbol, limit=6):
    symbol = symbol.upper().removesuffix(".NS").removesuffix(".BO")
    sector = INDIAN_EQUITY_UNIVERSE.get(symbol, {}).get("sector")
    names = [
        key
        for key, info in INDIAN_EQUITY_UNIVERSE.items()
        if key != symbol and sector and info.get("sector") == sector
    ][:limit]
    quotes = await get_market_provider().get_bulk_quotes(names) if names else []
    return {
        "sector": sector,
        "symbols": names,
        "quotes": quotes,
        "scope": "Curated sector peers, not an exhaustive peer universe",
    }
