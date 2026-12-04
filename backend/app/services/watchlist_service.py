from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.integrations.market_data.errors import ProviderUnavailable
from app.market.equity_universe import INDIAN_EQUITY_UNIVERSE
from app.market.symbols import INSTRUMENT_CATALOG, normalize_symbol
from app.models.watchlists import Instrument, Watchlist, WatchlistItem
from app.services.market_data_service import get_market_provider


async def owned(db, user_id, list_id):
    item = await db.scalar(
        select(Watchlist).where(Watchlist.id == list_id, Watchlist.user_id == user_id)
    )
    if item is None:
        raise HTTPException(404, "Watchlist not found")
    return item


async def list_watchlists(db, user_id, limit=50, offset=0):
    return (
        await db.scalars(
            select(Watchlist)
            .where(Watchlist.user_id == user_id)
            .order_by(Watchlist.created_at, Watchlist.id)
            .limit(limit)
            .offset(offset)
        )
    ).all()


async def create_watchlist(db, user_id, name):
    count = await db.scalar(
        select(func.count()).select_from(Watchlist).where(Watchlist.user_id == user_id)
    )
    if count >= 20:
        raise HTTPException(409, "A maximum of 20 watchlists is supported")
    watchlist = Watchlist(user_id=user_id, name=name)
    db.add(watchlist)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(409, "A watchlist with this name already exists") from None
    return await owned(db, user_id, watchlist.id)


async def rename_watchlist(db, user_id, list_id, name):
    item = await owned(db, user_id, list_id)
    item.name = name
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(409, "A watchlist with this name already exists") from None
    return await owned(db, user_id, list_id)


async def add_member(db, user_id, list_id, payload, _retry=True):
    watchlist = await owned(db, user_id, list_id)
    raw = payload.symbol.strip().upper()
    if (raw.endswith(".BO") and payload.exchange != "BSE") or (
        raw.endswith(".NS") and payload.exchange != "NSE"
    ):
        raise HTTPException(422, "Symbol suffix and exchange must agree")
    symbol = normalize_symbol(raw.removesuffix(".NS").removesuffix(".BO"))
    instrument = await db.scalar(
        select(Instrument).where(
            Instrument.symbol == symbol, Instrument.exchange == payload.exchange
        )
    )
    if not instrument:
        company = (
            (INDIAN_EQUITY_UNIVERSE.get(symbol) or INSTRUMENT_CATALOG.get(symbol))
            if payload.exchange == "NSE"
            else None
        )
        provider_key = None
        source = "Curated NSE research directory; listing activity not verified"
        if not company:
            lookup = symbol + (".BO" if payload.exchange == "BSE" else ".NS")
            try:
                company = await get_market_provider().get_company_info(lookup)
            except ProviderUnavailable:
                raise
            if not company:
                raise HTTPException(404, "Instrument could not be verified")
            provider_key = company.get("provider_instrument_key")
            source = company.get("source", "Selected provider metadata")
        instrument = Instrument(
            symbol=symbol,
            exchange=payload.exchange,
            company_name=company.get("company_name") or company.get("name") or symbol,
            isin=company.get("isin"),
            provider_key=provider_key,
            metadata_source=source,
        )
        db.add(instrument)
        try:
            await db.flush()
        except IntegrityError:
            await db.rollback()
            # Another transaction may have registered this same venue/security.
            if not _retry:
                raise HTTPException(
                    409, "Instrument registration conflicted; please retry"
                ) from None
            return await add_member(db, user_id, list_id, payload, _retry=False)
    existing = await db.scalar(
        select(WatchlistItem).where(
            WatchlistItem.watchlist_id == list_id, WatchlistItem.instrument_id == instrument.id
        )
    )
    if existing:
        return await owned(db, user_id, list_id)
    if len(watchlist.items) >= 100:
        raise HTTPException(409, "A maximum of 100 instruments per watchlist is supported")
    db.add(WatchlistItem(watchlist_id=list_id, instrument_id=instrument.id))
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
    db.expire_all()
    return await owned(db, user_id, list_id)


async def remove_member(db, user_id, list_id, member_id):
    await owned(db, user_id, list_id)
    member = await db.scalar(
        select(WatchlistItem).where(
            WatchlistItem.id == member_id, WatchlistItem.watchlist_id == list_id
        )
    )
    if not member:
        raise HTTPException(404, "Watchlist member not found")
    await db.delete(member)
    await db.commit()


async def delete_watchlist(db, user_id, list_id):
    item = await owned(db, user_id, list_id)
    await db.delete(item)
    await db.commit()
