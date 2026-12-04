"""User-authorized news ingestion, optional local FinBERT and explicit score coverage."""

import asyncio
import hashlib
import json
import re
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.core.config import settings
from app.models.research import ArticleInstrument, NewsArticle
from app.services.market_data_service import get_market_provider
from app.services.research_service import lookup_instrument, private_import, resolve_instrument
from smartstock_ml.technical_indicators import compute_indicators_series


def canonical_url(url):
    parts = urlsplit(str(url))
    if parts.scheme != "https" or not parts.hostname or parts.username or parts.password:
        raise HTTPException(422, "Article source must be an HTTPS URL without credentials")
    query = urlencode(
        sorted(
            (key, value)
            for key, value in parse_qsl(parts.query)
            if not key.lower().startswith("utm_") and key.lower() not in {"fbclid", "gclid"}
        )
    )
    return urlunsplit(("https", parts.netloc.lower(), parts.path.rstrip("/") or "/", query, ""))


@lru_cache(maxsize=1)
def finbert_pipeline():
    if (
        not settings.FINBERT_PRIVATE_USE_APPROVED
        or settings.MARKET_DATA_USAGE != "private"
        or settings.ENVIRONMENT == "production"
        or not settings.FINBERT_MODEL_PATH
        or not settings.FINBERT_REVISION
    ):
        return None
    from transformers import AutoModelForSequenceClassification, AutoTokenizer, pipeline

    root = Path(settings.FINBERT_MODEL_PATH)
    provenance = json.loads((root / "provenance.json").read_text(encoding="utf-8"))
    expected = (
        provenance.get("sha256")
        or provenance.get("model_sha256")
        or provenance.get("checksums", {}).get("model.safetensors")
    )
    if (
        provenance.get("revision") != settings.FINBERT_REVISION
        or hashlib.sha256((root / "model.safetensors").read_bytes()).hexdigest() != expected
    ):
        raise ValueError("Local FinBERT provenance/checksum mismatch")

    tokenizer = AutoTokenizer.from_pretrained(
        settings.FINBERT_MODEL_PATH, local_files_only=True, trust_remote_code=False
    )
    model = AutoModelForSequenceClassification.from_pretrained(
        settings.FINBERT_MODEL_PATH,
        local_files_only=True,
        trust_remote_code=False,
        use_safetensors=True,
    )
    return pipeline("text-classification", model=model, tokenizer=tokenizer, device=-1)


async def sentiment(text):
    def run():
        pipe = finbert_pipeline()
        if pipe is None:
            return None
        raw = pipe(text, truncation=True, max_length=512, top_k=None)
        if raw and isinstance(raw[0], list):
            raw = raw[0]
        scores = {item["label"].lower(): float(item["score"]) for item in raw}
        if set(scores) != {"positive", "neutral", "negative"}:
            return None
        evaluation = None
        if settings.FINBERT_EVALUATION_PATH:
            try:
                evidence = json.loads(
                    Path(settings.FINBERT_EVALUATION_PATH).read_text(encoding="utf-8")
                )
                if (
                    evidence.get("model_revision") == settings.FINBERT_REVISION
                    and evidence.get("is_fixture") is False
                    and evidence.get("observations", 0) >= 100
                ):
                    evaluation = {
                        key: evidence[key]
                        for key in [
                            "dataset_version",
                            "observations",
                            "balanced_accuracy",
                            "macro_f1",
                            "log_loss",
                            "evaluation_scope",
                        ]
                    }
            except (OSError, ValueError, KeyError):
                pass
        return {
            "model": "ProsusAI/finbert",
            "revision": settings.FINBERT_REVISION,
            "scores": scores,
            "label": max(scores, key=scores.get),
            "score": scores["positive"] - scores["negative"],
            "status": "RETROSPECTIVE_BENCHMARK_EVALUATED"
            if evaluation
            else "MODEL_INFERENCE_UNEVALUATED",
            "evaluation": evaluation,
            "notice": "Headline-level model interpretation, not human ground truth or entity-specific sentiment. Retrospective benchmark does not certify current Indian-news quality."
            if evaluation
            else "Model output; Indian-company sentiment evaluation is not yet verified",
        }

    try:
        return await asyncio.to_thread(run)
    except (ImportError, OSError, ValueError, RuntimeError):
        return None


async def import_article(db, user, payload):
    private_import()
    now = datetime.now(timezone.utc)
    if payload.published_at > now:
        raise HTTPException(422, "Article publication cannot be in the future")
    url = canonical_url(payload.url)
    title = " ".join(payload.title.split())
    if not title:
        raise HTTPException(422, "Article title cannot be blank")
    digest = hashlib.sha256(url.encode()).hexdigest()
    normalized = re.sub(r"[^a-z0-9 ]", "", title.casefold())
    tokens = sorted(set(normalized.split()))
    cluster = hashlib.sha256(" ".join(tokens).encode()).hexdigest()
    row = await db.scalar(
        select(NewsArticle).where(NewsArticle.user_id == user.id, NewsArticle.dedup_key == digest)
    )
    duplicate = row is not None
    if row is None:
        row = NewsArticle(
            user_id=user.id,
            dedup_key=digest,
            cluster_key=cluster,
            title=title,
            excerpt=payload.excerpt,
            source=payload.source,
            url=url,
            published_at=payload.published_at.astimezone(timezone.utc).isoformat(),
            sentiment=await sentiment(title + " " + payload.excerpt),
            is_fixture=payload.is_fixture,
        )
        try:
            async with db.begin_nested():
                db.add(row)
                await db.flush()
        except IntegrityError:
            row = await db.scalar(
                select(NewsArticle).where(
                    NewsArticle.user_id == user.id, NewsArticle.dedup_key == digest
                )
            )
            if row is None:
                raise HTTPException(409, "Article import conflict; retry") from None
            duplicate = True
    if (
        row.is_fixture != payload.is_fixture
        or row.title != title
        or row.excerpt != payload.excerpt
        or row.source != payload.source
        or datetime.fromisoformat(row.published_at) != payload.published_at
    ):
        raise HTTPException(409, "Source URL already has a different immutable article record")
    for item in payload.instruments:
        instrument = await resolve_instrument(db, item.symbol, item.exchange)
        link = await db.scalar(
            select(ArticleInstrument).where(
                ArticleInstrument.article_id == row.id,
                ArticleInstrument.instrument_id == instrument.id,
            )
        )
        if link is None:
            try:
                async with db.begin_nested():
                    db.add(ArticleInstrument(article_id=row.id, instrument_id=instrument.id))
                    await db.flush()
            except IntegrityError:
                pass
    await db.commit()
    return {
        "id": row.id,
        "duplicate": duplicate,
        "sentiment_status": (row.sentiment or {}).get("status", "UNAVAILABLE"),
    }


async def news(db, user, symbol, exchange="NSE", include_fixtures=False):
    instrument = await lookup_instrument(db, symbol, exchange)
    if instrument is None:
        return []
    rows = (
        await db.scalars(
            select(NewsArticle)
            .join(ArticleInstrument, ArticleInstrument.article_id == NewsArticle.id)
            .where(NewsArticle.user_id == user.id, ArticleInstrument.instrument_id == instrument.id)
            .order_by(NewsArticle.published_at.desc())
            .limit(100)
        )
    ).all()
    rows = [row for row in rows if include_fixtures or not row.is_fixture]
    await db.commit()
    return [
        {
            "id": row.id,
            "title": row.title,
            "excerpt": row.excerpt,
            "source": row.source,
            "url": row.url,
            "published_at": row.published_at,
            "retrieved_at": (
                row.created_at.replace(tzinfo=timezone.utc)
                if row.created_at.tzinfo is None
                else row.created_at
            ).isoformat(),
            "cluster_key": row.cluster_key,
            "sentiment": row.sentiment,
            "is_fixture": row.is_fixture,
            "data_status": "FIXTURE" if row.is_fixture else "USER_IMPORTED",
        }
        for row in rows
    ]


async def intelligence(db, user, symbol, exchange="NSE"):
    articles = await news(db, user, symbol, exchange)
    technical = None
    technical_notice = None
    provider = get_market_provider()
    try:
        bars = await provider.get_historical_prices(
            symbol + (".BO" if exchange == "BSE" and not symbol.endswith(".BO") else ""),
            timeframe="3M",
        )
        if any(
            row.get("data_status") != "HISTORICAL" or row.get("source") != provider.provider_name()
            for row in bars
        ):
            raise ValueError("Cannot mix fixture/stale inputs with sourced news")
        values = compute_indicators_series(bars)["latest"]
        rsi = values["rsi"]
        if rsi is not None and values["macd_histogram"] is not None:
            # A disclosed descriptive score; never a trained probability.
            technical = max(
                0,
                min(
                    100,
                    50
                    + (rsi - 50) * 0.5
                    + (
                        15
                        if values["macd_histogram"] > 0
                        else -15
                        if values["macd_histogram"] < 0
                        else 0
                    ),
                ),
            )
    except Exception:
        technical_notice = "Selected provider history unavailable; no technical substitute used"
    cutoff = datetime.now(timezone.utc) - timedelta(days=7)
    clusters = {}
    for article in articles:
        if article["sentiment"] and datetime.fromisoformat(article["published_at"]) >= cutoff:
            clusters.setdefault(article["cluster_key"], article["sentiment"]["score"])
    sentiment_value = 50 * (1 + sum(clusters.values()) / len(clusters)) if clusters else None
    complete = technical is not None and sentiment_value is not None
    return {
        "score": round(0.6 * technical + 0.4 * sentiment_value, 2) if complete else None,
        "status": "DESCRIPTIVE_UNEVALUATED_SCORE" if complete else "INSUFFICIENT_COVERAGE",
        "components": {
            "technical": {"value": technical, "weight": 0.6, "notice": technical_notice},
            "sentiment": {
                "value": sentiment_value,
                "weight": 0.4,
                "clusters": len(clusters),
                "window_days": 7,
            },
        },
        "coverage": (int(technical is not None) + int(sentiment_value is not None)) / 2,
        "as_of": datetime.now(timezone.utc).isoformat(),
        "provider": provider.provider_name(),
        "methodology": "v1: 60% RSI/MACD descriptive technical score, 40% mean unique-headline-cluster sentiment (7 days). No reweighting when inputs are missing. Not a probability, recommendation or evaluated predictive measure.",
    }
