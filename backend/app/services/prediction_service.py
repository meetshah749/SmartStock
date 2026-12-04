import asyncio
import hashlib
from pathlib import Path

from app.core.config import settings
from app.services.market_data_service import get_market_provider
from smartstock_ml.predictions import infer


async def prediction(symbol, horizon=5):
    if not settings.PREDICTION_ARTIFACT_DIR:
        return {
            "status": "UNAVAILABLE",
            "notice": "No trusted evaluated model artifact is configured. Rule-based signals remain separate.",
        }
    provider = get_market_provider()
    try:
        company = await provider.get_company_info(symbol)
        quote = await provider.get_stock_quote(symbol)
        history = await provider.get_historical_prices(symbol, timeframe="1Y")
        if not quote or not company or not history:
            raise ValueError("Inference data is unavailable")
        key = company.get("provider_instrument_key") or quote.get("instrument_id")
        # Registry directory is server configuration, never a client-supplied path.
        root = Path(settings.PREDICTION_ARTIFACT_DIR)
        instrument_directory = root / hashlib.sha256(str(key).encode()).hexdigest()[:24]
        if instrument_directory.is_dir():
            root = instrument_directory
        return await asyncio.to_thread(
            infer,
            root,
            history,
            instrument_id=key,
            source=history[-1].get("source"),
            adjustment_status=history[-1].get("adjustment_status"),
            horizon=horizon,
            max_age_days=settings.PREDICTION_MAX_AGE_DAYS,
        )
    except (ImportError, FileNotFoundError, KeyError, ValueError, TypeError, OSError):
        return {
            "status": "UNAVAILABLE",
            "notice": "An eligible evaluated model and matching source data are unavailable. No prediction or confidence was invented.",
        }
