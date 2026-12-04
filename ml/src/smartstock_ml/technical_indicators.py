import math
from datetime import datetime, timedelta, timezone
from statistics import pstdev
from typing import Any, Dict, List, Optional


def _period(period: int):
    if isinstance(period, bool) or not isinstance(period, int) or period < 1:
        raise ValueError("Period must be a positive integer")


def calculate_sma(prices: List[float], period: int) -> List[Optional[float]]:
    _period(period)
    sma = []
    for i in range(len(prices)):
        if i < period - 1:
            sma.append(None)
        else:
            window = prices[i - period + 1 : i + 1]
            sma.append(round(sum(window) / period, 2))
    return sma


def calculate_ema(prices: List[float], period: int) -> List[Optional[float]]:
    _period(period)
    ema = []
    k = 2 / (period + 1)
    prev_ema = None

    for i in range(len(prices)):
        if i < period - 1:
            ema.append(None)
        elif i == period - 1:
            window = prices[:period]
            prev_ema = sum(window) / period
            ema.append(round(prev_ema, 2))
        else:
            curr_ema = (prices[i] * k) + (prev_ema * (1 - k))
            prev_ema = curr_ema
            ema.append(round(curr_ema, 2))
    return ema


def calculate_rsi(prices: List[float], period: int = 14) -> List[Optional[float]]:
    _period(period)
    rsi = [None] * len(prices)
    if len(prices) <= period:
        return rsi

    gains = []
    losses = []
    for i in range(1, len(prices)):
        diff = prices[i] - prices[i - 1]
        if diff >= 0:
            gains.append(diff)
            losses.append(0.0)
        else:
            gains.append(0.0)
            losses.append(abs(diff))

    if len(gains) < period:
        return rsi

    avg_gain = sum(gains[:period]) / period
    avg_loss = sum(losses[:period]) / period

    if avg_loss == 0:
        rsi[period] = 50.0 if avg_gain == 0 else 100.0
    else:
        rs = avg_gain / avg_loss
        rsi[period] = round(100 - (100 / (1 + rs)), 2)

    for i in range(period + 1, len(prices)):
        idx = i - 1
        avg_gain = (avg_gain * (period - 1) + gains[idx]) / period
        avg_loss = (avg_loss * (period - 1) + losses[idx]) / period

        if avg_loss == 0:
            rsi[i] = 50.0 if avg_gain == 0 else 100.0
        else:
            rs = avg_gain / avg_loss
            rsi[i] = round(100 - (100 / (1 + rs)), 2)

    return rsi


def calculate_macd(
    prices: List[float], fast: int = 12, slow: int = 26, signal_period: int = 9
) -> Dict[str, List[Optional[float]]]:
    _period(signal_period)
    if fast >= slow:
        raise ValueError("MACD fast period must be shorter than slow period")
    ema_fast = calculate_ema(prices, fast)
    ema_slow = calculate_ema(prices, slow)

    macd_line: List[Optional[float]] = []
    valid_macd_values: List[float] = []
    valid_indices: List[int] = []

    for i in range(len(prices)):
        if ema_fast[i] is not None and ema_slow[i] is not None:
            val = round(ema_fast[i] - ema_slow[i], 2)
            macd_line.append(val)
            valid_macd_values.append(val)
            valid_indices.append(i)
        else:
            macd_line.append(None)

    signal_line: List[Optional[float]] = [None] * len(prices)
    histogram: List[Optional[float]] = [None] * len(prices)

    if len(valid_macd_values) >= signal_period:
        signal_calc = calculate_ema(valid_macd_values, signal_period)
        for idx, sig in zip(valid_indices, signal_calc):
            signal_line[idx] = sig
            if macd_line[idx] is not None and sig is not None:
                histogram[idx] = round(macd_line[idx] - sig, 2)

    return {
        "macd_line": macd_line,
        "signal_line": signal_line,
        "histogram": histogram,
    }


def calculate_bollinger(prices: List[float], period: int = 20, multiplier: float = 2):
    _period(period)
    if not math.isfinite(multiplier) or multiplier <= 0:
        raise ValueError("Band multiplier must be finite and positive")
    middle, upper, lower = [], [], []
    for index in range(len(prices)):
        if index < period - 1:
            middle.append(None)
            upper.append(None)
            lower.append(None)
            continue
        window = prices[index - period + 1 : index + 1]
        mean = sum(window) / period
        deviation = multiplier * pstdev(window)
        middle.append(round(mean, 4))
        upper.append(round(mean + deviation, 4))
        lower.append(round(mean - deviation, 4))
    return dict(middle=middle, upper=upper, lower=lower)


def _ohlcv(row, *, volume=False):
    fields = ("high", "low", "close", "volume") if volume else ("high", "low", "close")
    try:
        values = [float(row[field]) for field in fields]
        if any(isinstance(row[field], bool) for field in fields):
            return None
        high, low, close = values[:3]
        if not all(math.isfinite(value) for value in values) or not 0 < low <= close <= high:
            return None
        if volume and values[3] < 0:
            return None
        return values
    except (KeyError, ValueError, TypeError, OverflowError):
        return None


def calculate_atr(history: List[Dict[str, Any]], period: int = 14):
    _period(period)
    result, ranges, previous, average = [], [], None, None
    for row in history:
        values = _ohlcv(row)
        if values is None:
            result.append(None)
            ranges, previous, average = [], None, None
            continue
        high, low, close = values
        true_range = (
            max(high - low, abs(high - previous), abs(low - previous))
            if previous is not None
            else high - low
        )
        previous = close
        ranges.append(true_range)
        if len(ranges) < period:
            result.append(None)
            continue
        average = (
            sum(ranges) / period
            if average is None
            else (average * (period - 1) + true_range) / period
        )
        result.append(round(average, 4))
        ranges = ranges[-period:]
    return result


def calculate_session_vwap(history: List[Dict[str, Any]], *, intraday: bool = False):
    result = []
    session, weighted, total, invalid = None, 0.0, 0.0, False
    for row in history:
        if not intraday:
            result.append(None)
            continue
        try:
            stamp = datetime.fromisoformat(str(row["timestamp"]).replace("Z", "+00:00"))
            if stamp.tzinfo is None:
                raise ValueError("Timestamp needs timezone")
            day = stamp.astimezone(timezone(timedelta(hours=5, minutes=30))).date()
        except (KeyError, ValueError, TypeError):
            # An unassignable bar may belong to the current session: do not bridge it.
            invalid = True
            result.append(None)
            continue
        if day != session:
            session, weighted, total, invalid = day, 0.0, 0.0, False
        values = _ohlcv(row, volume=True)
        if values is None:
            invalid = True
        if invalid:
            result.append(None)
            continue
        high, low, close, volume = values
        weighted += ((high + low + close) / 3) * volume
        total += volume
        result.append(round(weighted / total, 4) if total > 0 else None)
    return result


def compute_indicators_series(
    history: List[Dict[str, Any]], *, intraday: bool = False
) -> Dict[str, Any]:

    closes = [item["close"] for item in history]
    if any(
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
        or value <= 0
        for value in closes
    ):
        raise ValueError("Indicator closes must be finite positive numbers")

    sma20 = calculate_sma(closes, 20)
    sma50 = calculate_sma(closes, 50)
    ema12 = calculate_ema(closes, 12)
    ema26 = calculate_ema(closes, 26)
    rsi14 = calculate_rsi(closes, 14)
    macd = calculate_macd(closes, 12, 26, 9)

    latest_rsi = rsi14[-1] if rsi14 else None
    latest_hist = macd["histogram"][-1] if macd["histogram"] else None

    rsi_status = "UNAVAILABLE" if latest_rsi is None else "NEUTRAL"
    if latest_rsi is not None and latest_rsi >= 70:
        rsi_status = "OVERBOUGHT"
    elif latest_rsi is not None and latest_rsi <= 30:
        rsi_status = "OVERSOLD"

    macd_status = (
        "UNAVAILABLE"
        if latest_hist is None
        else "BULLISH"
        if latest_hist > 0
        else "BEARISH"
        if latest_hist < 0
        else "NEUTRAL"
    )
    bollinger = calculate_bollinger(closes)
    atr = calculate_atr(history)
    vwap = calculate_session_vwap(history, intraday=intraday)

    return {
        "sma20": sma20,
        "sma50": sma50,
        "ema12": ema12,
        "ema26": ema26,
        "rsi14": rsi14,
        "macd": macd,
        "bollinger20": bollinger,
        "atr14": atr,
        "session_vwap": vwap,
        "methodology": {
            "bollinger": "20 bars; population standard deviation; 2 deviations",
            "atr": "Wilder smoothing; 14 bars; first true range is high minus low",
            "vwap": "Intraday typical price weighted by volume; resets each Asia/Kolkata date"
            if intraday
            else "Unavailable: daily bars cannot establish session VWAP",
        },
        "latest": {
            "rsi": latest_rsi,
            "rsi_status": rsi_status,
            "macd_histogram": latest_hist,
            "macd_status": macd_status,
            "sma20": next((s for s in reversed(sma20) if s is not None), None),
            "atr14": atr[-1] if atr else None,
            "bollinger_upper": bollinger["upper"][-1] if closes else None,
            "bollinger_lower": bollinger["lower"][-1] if closes else None,
            "session_vwap": vwap[-1] if vwap else None,
        },
    }
