"""Financial record validation; retrieval time never substitutes exchange time."""

import math
from datetime import datetime, timezone
from typing import Any


def number(value: Any, *, positive: bool = False) -> float | None:
    if isinstance(value, bool) or value is None:
        return None
    try:
        result = float(value)
    except (ValueError, TypeError, OverflowError):
        return None
    if not math.isfinite(result) or (positive and result <= 0):
        return None
    return result


def timestamp(value: Any) -> str | None:
    try:
        if isinstance(value, (float, int)) and not isinstance(value, bool):
            parsed = datetime.fromtimestamp(value / 1000 if value > 1e11 else value, timezone.utc)
        elif isinstance(value, str):
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        else:
            return None
        if parsed.tzinfo is None:
            return None
        return parsed.astimezone(timezone.utc).isoformat()
    except (ValueError, OverflowError, OSError):
        return None


def validate_candle(row: dict) -> bool:
    values = [number(row.get(key), positive=True) for key in ("open", "high", "low", "close")]
    if any(value is None for value in values) or timestamp(row.get("timestamp")) is None:
        return False
    opening, high, low, closing = values
    volume = number(row.get("volume"))
    return (
        low <= min(opening, closing) <= max(opening, closing) <= high
        and volume is not None
        and volume >= 0
    )
