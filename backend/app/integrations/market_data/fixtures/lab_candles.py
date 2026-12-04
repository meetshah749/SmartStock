"""Deterministic hypothetical daily Lab input, never a recorded exchange history."""

import hashlib
from datetime import datetime, time, timedelta, timezone

from fastapi import HTTPException

from app.market.symbols import INDICES_CATALOG, INSTRUMENT_CATALOG, normalize_symbol


def lab_fixture(symbol, exchange, start, end):
    if exchange == "BSE" or symbol.upper().endswith(".BO"):
        raise HTTPException(422, "The development Lab fixture catalog supports NSE labels only")
    canonical = normalize_symbol(symbol)
    info = INSTRUMENT_CATALOG.get(canonical) or INDICES_CATALOG.get(canonical)
    if info is None:
        raise HTTPException(422, "No explicit development fixture exists for this symbol")
    if (end - start).days > 365 * 5:
        raise HTTPException(422, "Development Lab periods are limited to five years")
    base = info.get("base_price", info.get("price"))
    seed = int(hashlib.sha256(canonical.encode()).hexdigest()[:6], 16)
    day = start - timedelta(days=450)
    rows = []
    while day <= end:
        if day.weekday() < 5:
            index = (day - datetime(2000, 1, 1).date()).days
            factor = 0.85 + ((index + seed) % 101) / 500 + ((index + seed) % 13) / 1000
            opening = round(base * factor, 2)
            closing = round(opening * (1 + (((index + seed) % 7) - 3) / 1000), 2)
            rows.append(
                {
                    "timestamp": datetime.combine(
                        day, time(15, 30), tzinfo=timezone(timedelta(hours=5, minutes=30))
                    ).isoformat(),
                    "open": opening,
                    "high": round(max(opening, closing) * 1.01, 2),
                    "low": round(min(opening, closing) * 0.99, 2),
                    "close": closing,
                    "volume": 100000 + ((index + seed) % 100) * 1000,
                    "source": "Explicit Lab Development Fixture",
                    "data_status": "DEVELOPMENT DATA",
                    "bar_interval": "1d",
                    "adjustment_status": "FIXTURE_NO_CORPORATE_ACTIONS",
                }
            )
        day += timedelta(days=1)
    return rows, canonical if canonical == "NIFTY50" else canonical + ".NS"
