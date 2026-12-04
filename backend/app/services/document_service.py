import hashlib
import json
from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy import func, select, update

from app.models.documents import SavedDocument
from app.schemas.documents import ResearchPreferences
from app.services import (
    intelligence_service,
    portfolio_risk_service,
    research_service,
    simulation_service,
)
from app.services.market_data_service import get_market_provider
from app.services.trading_service import lock_wallet


def serialize(row):
    created = (
        row.created_at.replace(tzinfo=timezone.utc)
        if row.created_at.tzinfo is None
        else row.created_at
    )
    return {
        "id": row.id,
        "name": row.name,
        "kind": row.kind,
        "version": row.version,
        "created_at": created.isoformat(),
        "data": row.data,
    }


async def owned(db, user, kind, document_id):
    row = await db.scalar(
        select(SavedDocument).where(
            SavedDocument.id == document_id,
            SavedDocument.user_id == user.id,
            SavedDocument.kind == kind,
        )
    )
    if row is None:
        raise HTTPException(404, "Document not found for this account")
    return row


async def listing(db, user, kind):
    rows = (
        await db.scalars(
            select(SavedDocument)
            .where(SavedDocument.user_id == user.id, SavedDocument.kind == kind)
            .order_by(SavedDocument.created_at.desc())
            .limit(100)
        )
    ).all()
    return [serialize(row) for row in rows]


async def insert(db, user, kind, name, data, *, instrument_id=None, digest=None):
    # Serialize per-account size limits and deduplication with other document writes.
    await lock_wallet(db, user.id)
    if digest:
        existing = await db.scalar(
            select(SavedDocument).where(
                SavedDocument.user_id == user.id,
                SavedDocument.kind == kind,
                SavedDocument.digest == digest,
            )
        )
        if existing:
            return serialize(existing)
    count = await db.scalar(
        select(func.count())
        .select_from(SavedDocument)
        .where(SavedDocument.user_id == user.id, SavedDocument.kind == kind)
    )
    if count >= (500 if kind == "shareholding" else 100):
        raise HTTPException(409, "Saved document limit reached; remove unused documents first")
    if len(json.dumps(data)) > 1000000:
        raise HTTPException(413, "Report is too large; reduce the source record count")
    row = SavedDocument(
        user_id=user.id,
        kind=kind,
        name=name.strip(),
        data=data,
        instrument_id=instrument_id,
        digest=digest,
    )
    db.add(row)
    await db.commit()
    return serialize(row)


async def save_strategy(db, user, payload, document_id=None):
    data = payload.model_dump(mode="json", exclude={"version"})
    if document_id is None:
        return await insert(db, user, "strategy", payload.name, data)
    row = await owned(db, user, "strategy", document_id)
    if payload.version is None:
        raise HTTPException(422, "The current version is required when editing a strategy")
    result = await db.execute(
        update(SavedDocument)
        .where(
            SavedDocument.id == row.id,
            SavedDocument.user_id == user.id,
            SavedDocument.version == payload.version,
        )
        .values(name=payload.name, data=data, version=payload.version + 1)
        .execution_options(synchronize_session=False)
    )
    if result.rowcount != 1:
        raise HTTPException(409, "Strategy changed in another session; reload before editing")
    await db.commit()
    await db.refresh(row)
    return serialize(row)


async def remove(db, user, kind, document_id):
    row = await owned(db, user, kind, document_id)
    if row.data.get("kind") == "simulation_reset":
        raise HTTPException(
            409, "Reset archives are financial history and cannot be deleted as ordinary reports"
        )
    await db.delete(row)
    await db.commit()


async def preferences(db, user, payload=None):
    if payload is not None:
        await lock_wallet(db, user.id)
    row = await db.scalar(
        select(SavedDocument).where(
            SavedDocument.user_id == user.id,
            SavedDocument.kind == "preferences",
            SavedDocument.digest == "preferences",
        )
    )
    if payload is None:
        return row.data if row else ResearchPreferences().model_dump()
    if row:
        row.data = payload.model_dump()
        row.version += 1
    else:
        db.add(
            SavedDocument(
                user_id=user.id,
                kind="preferences",
                name="Research defaults",
                digest="preferences",
                data=payload.model_dump(),
            )
        )
    await db.commit()
    return payload.model_dump()


async def import_shareholding(db, user, payload):
    research_service.private_import()
    now = datetime.now(timezone.utc)
    if (
        payload.period_end > now.date()
        or payload.published_at > now
        or payload.published_at.date() < payload.period_end
    ):
        raise HTTPException(422, "Publication must follow the period and cannot be in the future")
    instrument = await research_service.resolve_instrument(db, payload.symbol, payload.exchange)
    data = payload.model_dump(mode="json", exclude={"rights_confirmed"})
    data["published_at"] = payload.published_at.astimezone(timezone.utc).isoformat()
    digest = hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()
    return await insert(
        db,
        user,
        "shareholding",
        f"{instrument.symbol} {payload.period_end}",
        data,
        instrument_id=instrument.id,
        digest=digest,
    )


async def shareholdings(db, user, symbol, exchange="NSE", as_of=None, include_fixtures=False):
    as_of = as_of or datetime.now(timezone.utc)
    if as_of.tzinfo is None:
        raise HTTPException(422, "As-of timestamp requires a timezone")
    instrument = await research_service.lookup_instrument(db, symbol, exchange)
    if instrument is None:
        return {"snapshots": [], "status": "UNAVAILABLE"}
    rows = (
        await db.scalars(
            select(SavedDocument)
            .where(
                SavedDocument.user_id == user.id,
                SavedDocument.kind == "shareholding",
                SavedDocument.instrument_id == instrument.id,
            )
            .limit(500)
        )
    ).all()
    selected = {}
    for row in rows:
        if (
            row.data["is_fixture"]
            and not include_fixtures
            or datetime.fromisoformat(row.data["published_at"]) > as_of
        ):
            continue
        key = row.data["period_end"]
        previous = selected.get(key)
        if (
            previous
            and datetime.fromisoformat(row.data["published_at"])
            == datetime.fromisoformat(previous.data["published_at"])
            and row.data != previous.data
        ):
            raise HTTPException(409, "Conflicting equal-time shareholding publications")
        if previous is None or datetime.fromisoformat(
            row.data["published_at"]
        ) > datetime.fromisoformat(previous.data["published_at"]):
            selected[key] = row
    return {
        "snapshots": [serialize(row) for _, row in sorted(selected.items(), reverse=True)],
        "status": "USER_IMPORTED" if selected else "UNAVAILABLE",
        "notice": "Owned authorized disclosures; categories are disjoint percentages, not independently verified source coverage.",
    }


def sources_in(data):
    result = []

    def visit(value):
        if isinstance(value, dict):
            for key, child in value.items():
                if (
                    key in {"url", "source_url"}
                    and isinstance(child, str)
                    and child.startswith("https://")
                    and child not in result
                ):
                    result.append(child)
                else:
                    visit(child)
        elif isinstance(value, list):
            for child in value:
                visit(child)

    visit(data)
    return [
        {
            "id": f"S{index + 1}",
            "url": url,
            "status": "USER_SUPPLIED_SOURCE_NOT_INDEPENDENTLY_VERIFIED",
        }
        for index, url in enumerate(result)
    ]


async def create_report(db, user, payload):
    stamp = datetime.now(timezone.utc).isoformat()
    if payload.kind == "stock":
        symbol = payload.symbol + (
            ".BO" if payload.exchange == "BSE" and not payload.symbol.endswith(".BO") else ""
        )
        try:
            quote = await get_market_provider().get_stock_quote(symbol)
        except Exception:
            quote = None
        financials = await research_service.statements(db, user, payload.symbol, payload.exchange)
        articles = await intelligence_service.news(db, user, payload.symbol, payload.exchange)
        ownership = await shareholdings(db, user, payload.symbol, payload.exchange)
        data = {
            "quote": quote,
            "quote_status": (quote or {}).get("data_status", "UNAVAILABLE"),
            "statements": financials["statements"][-20:],
            "news": articles[:20],
            "shareholding": ownership,
            "scope": "Owned consolidated statements and authorized source imports. Maximum 20 statement/news records. Missing inputs are unavailable.",
        }
    else:
        data = {"equity_observation": await simulation_service.save_equity_snapshot(db, user)}
        from app.services.performance_service import performance

        data["account_performance"] = await performance(db, user)
        if payload.kind == "risk":
            try:
                data["risk"] = await portfolio_risk_service.risk(db, user)
            except HTTPException as error:
                data["risk"] = {
                    "status": "UNAVAILABLE",
                    "notice": str(error.detail),
                    "metrics": None,
                }
    context = {
        "schema_version": 1,
        "kind": payload.kind,
        "symbol": payload.symbol if payload.kind == "stock" else None,
        "exchange": payload.exchange if payload.kind == "stock" else None,
        "captured_at": stamp,
        "data": data,
        "user_notes": payload.notes,
        "notes_status": "USER_AUTHORED_NOT_VERIFIED",
        "sources": sources_in(data),
        "notice": "Immutable private research snapshot. Source labels, methodology and missing inputs are part of the report. Not a forecast or investment recommendation.",
    }
    return await insert(db, user, "report", payload.name, context)


def explain_report(row, question):
    from app.services.export_service import flat_rows

    words = [word.casefold() for word in question.split() if len(word) > 3]
    facts = [
        (key, value)
        for key, value in flat_rows(row.data["data"])
        if any(word in key.casefold() for word in words)
    ][:12]
    return {
        "mode": "deterministic_owned_report",
        "report_id": row.id,
        "reply": "\n".join(f"{key}: {value}" for key, value in facts)
        if facts
        else "This report contains only the saved source snapshot and disclosed unavailable inputs. Choose a field such as price, revenue, equity, volatility or source. No outside facts or forecasts were added.",
        "citations": row.data["sources"],
        "captured_at": row.data["captured_at"],
        "notice": "Source IDs reference supplied report URLs; imports are not independently verified. User notes cannot establish sourced financial facts.",
    }


async def news_feed(db, user, ticker=None):
    from app.models.research import ArticleInstrument, NewsArticle
    from app.models.watchlists import Instrument

    query = select(NewsArticle).where(
        NewsArticle.user_id == user.id, NewsArticle.is_fixture == False
    )
    if ticker:
        exchange = "BSE" if ticker.upper().endswith(".BO") else "NSE"
        instrument = await research_service.lookup_instrument(db, ticker, exchange)
        if instrument is None:
            return []
        query = query.join(ArticleInstrument, ArticleInstrument.article_id == NewsArticle.id).where(
            ArticleInstrument.instrument_id == instrument.id
        )
    prefs = await preferences(db, user)
    query = query.order_by(
        NewsArticle.published_at.asc()
        if prefs["news_sort"] == "oldest"
        else NewsArticle.published_at.desc()
    ).limit(50)
    articles = (await db.scalars(query)).unique().all()
    result = []
    for row in articles:
        symbols = (
            await db.scalars(
                select(Instrument.symbol)
                .join(ArticleInstrument, ArticleInstrument.instrument_id == Instrument.id)
                .where(ArticleInstrument.article_id == row.id)
            )
        ).all()
        sentiment = row.sentiment
        result.append(
            {
                "id": row.id,
                "title": row.title,
                "summary": row.excerpt,
                "publisher": row.source,
                "published_at": row.published_at,
                "url": row.url,
                "ticker_symbol": ", ".join(symbols),
                "category": "IMPORTED",
                "sentiment": {
                    "positive": "BULLISH",
                    "negative": "BEARISH",
                    "neutral": "NEUTRAL",
                }.get((sentiment or {}).get("label", "").lower(), "UNAVAILABLE"),
                "sentiment_score": sentiment.get("score") if sentiment else None,
                "sentiment_status": (sentiment or {}).get("status", "UNAVAILABLE"),
                "data_status": "USER_IMPORTED",
            }
        )
    return result
