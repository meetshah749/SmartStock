"""Completed-session evidence; deterministic rules, never forecasts or probabilities."""

import math
from dataclasses import asdict, dataclass
from datetime import datetime, time, timedelta, timezone
from statistics import median
from zoneinfo import ZoneInfo

from smartstock_ml.technical_indicators import compute_indicators_series

VERSION = "transparent-technical-v2"
IST = ZoneInfo("Asia/Kolkata")


@dataclass(frozen=True)
class AssessmentRules:
    swing_bars: int = 2
    level_lookback: int = 120
    minimum_pivots: int = 2
    minimum_pivot_spacing: int = 5
    cluster_atr: float = 0.5
    break_atr: float = 0.25
    break_price_percent: float = 0.2
    confirming_volume: float = 1.5
    weak_volume: float = 0.8
    strong_adx: float = 25
    weak_adx: float = 20
    elevated_volatility_ratio: float = 1.25
    subdued_volatility_ratio: float = 0.75
    discontinuity_percent: float = 25
    stale_days: int = 7


def percent(current, previous):
    return (current / previous - 1) * 100 if current is not None and previous else None


def delta(current, previous):
    return current - previous if current is not None and previous is not None else None


def direction(current, previous):
    change = delta(current, previous)
    return (
        "UNAVAILABLE"
        if change is None
        else "IMPROVING"
        if change > 0
        else "WEAKENING"
        if change < 0
        else "UNCHANGED"
    )


def stamp(row):
    value = datetime.fromisoformat(str(row["timestamp"]).replace("Z", "+00:00"))
    if value.tzinfo is None:
        raise ValueError("Historical timestamps must be timezone-aware")
    return value


def prepare_history(history, symbol, now, rules):
    """Do not sort, interpolate or bridge corrupt observations. Filter unfinished days."""
    rows, excluded, dates, last = [], 0, [], None
    exchange = "BSE" if symbol.endswith(".BO") or symbol.startswith("BSE_") else "NSE"
    for raw in history:
        value = stamp(raw)
        day = value.astimezone(IST).date()
        if last is not None and value <= last:
            raise ValueError("Duplicate or non-chronological historical timestamps")
        last = value
        if raw.get("bar_interval", "1d") not in {"1d", "1D", "day"}:
            raise ValueError("Assessment requires daily candles")
        if (
            value > now
            or datetime.combine(day, time(16, 15), IST) > now.astimezone(IST)
            or raw.get("is_complete") is False
        ):
            excluded += 1
            continue
        if day in dates:
            raise ValueError("Duplicate daily trading-session observations")
        dates.append(day)
        for key in ("open", "high", "low", "close"):
            v = raw.get(key)
            if (
                isinstance(v, bool)
                or not isinstance(v, (int, float))
                or not math.isfinite(v)
                or v <= 0
            ):
                raise ValueError(f"Invalid historical {key}")
        if (
            not raw["low"]
            <= min(raw["open"], raw["close"])
            <= max(raw["open"], raw["close"])
            <= raw["high"]
        ):
            raise ValueError("Invalid historical OHLC ordering")
        volume = raw.get("volume")
        if volume is not None and (
            isinstance(volume, bool)
            or not isinstance(volume, (int, float))
            or not math.isfinite(volume)
            or volume < 0
        ):
            raise ValueError("Invalid historical volume")
        declared = raw.get("symbol")
        if declared and declared.upper().removesuffix(".NS").removesuffix(
            ".BO"
        ) != symbol.upper().removesuffix(".NS").removesuffix(".BO"):
            raise ValueError("Historical stock identity mismatch")
        identity = raw.get("instrument_id") or raw.get("provider_instrument_key")
        if raw.get("exchange") and raw["exchange"] != exchange:
            raise ValueError("Historical exchange mismatch")
        if identity and "|" in identity and identity.split("_")[0] != exchange:
            raise ValueError("Historical instrument venue mismatch")
        if identity and (
            (identity.endswith(".BO") and exchange != "BSE")
            or (identity.endswith(".NS") and exchange != "NSE")
        ):
            raise ValueError("Historical provider venue mismatch")
        if identity and "_INDEX|" in identity and symbol not in {"NIFTY50", "BANKNIFTY", "SENSEX"}:
            raise ValueError("Index history cannot substitute for stock history")
        if identity and symbol in {"NIFTY50", "BANKNIFTY"}:
            permitted = {
                "NIFTY50": {"NSE_INDEX|Nifty 50", "^NSEI"},
                "BANKNIFTY": {"NSE_INDEX|Nifty Bank", "^NSEBANK"},
            }
            if identity not in permitted[symbol]:
                raise ValueError("Benchmark instrument identity mismatch")
        elif identity and identity.endswith((".NS", ".BO")):
            if identity.removesuffix(".NS").removesuffix(".BO") != symbol.removesuffix(
                ".NS"
            ).removesuffix(".BO"):
                raise ValueError("Historical provider symbol mismatch")
        if raw.get("currency") not in (None, "INR"):
            raise ValueError("Unsupported historical currency")
        rows.append(dict(raw))
    if len(rows) < 2:
        raise ValueError("At least two completed daily observations are required")
    for field in (
        "source",
        "currency",
        "instrument_id",
        "provider_instrument_key",
        "adjustment_status",
    ):
        if len({row[field] for row in rows if row.get(field) is not None}) > 1:
            raise ValueError(f"Inconsistent historical {field}")
    if any(
        abs(percent(b["close"], a["close"])) >= rules.discontinuity_percent
        for a, b in zip(rows, rows[1:])
    ):
        raise ValueError("Price discontinuity requires corporate-action/source review")
    age = (now.astimezone(IST).date() - dates[-1]).days
    if age > rules.stale_days:
        raise ValueError("Historical observations are stale (more than seven calendar days)")
    gaps = []
    for a, b in zip(dates, dates[1:]):
        day = a + timedelta(days=1)
        while day < b:
            if day.weekday() < 5:
                gaps.append(day.isoformat())
            day += timedelta(days=1)
    return rows, {
        "status": "PARTIAL",
        "observations": len(rows),
        "excluded_incomplete": excluded,
        "calendar_status": "UNVERIFIED",
        "unverified_weekday_gaps": gaps,
        "missing_sessions": [],
        "age_calendar_days": age,
        "freshness": "RECENT_OBSERVATION_CALENDAR_UNVERIFIED",
        "volume_missing": sum(row.get("volume") is None for row in rows),
        "warnings": [
            "Weekday gaps may be exchange holidays or suspensions; weekends are not presumed missing sessions.",
            "Adjustment is provider-reported; corporate actions below the 25% discontinuity guard may affect indicators.",
        ],
    }


def moving_average_metrics(series, close, i):
    result = {}
    for period in (20, 50, 200):
        values = series[f"sma{period}"]
        value, old = values[i], values[i - 5] if i >= 5 else None
        result[f"sma{period}"] = {
            "value": value,
            "previous": values[i - 1] if i > 0 else None,
            "distance_percent": percent(close, value),
            "change_5_sessions_percent": percent(value, old),
            "slope_window": 5,
            "status": "AVAILABLE" if value is not None else "UNAVAILABLE",
            "reason": None if value is not None else f"Requires {period} completed observations",
        }
    return result


def trend_status(mas, close, adx, plus, minus, rules):
    short, medium = mas["sma20"], mas["sma50"]
    if short["value"] is None or medium["value"] is None:
        return "Unavailable"
    slopes = [short["change_5_sessions_percent"], medium["change_5_sessions_percent"]]
    if close > short["value"] > medium["value"] and all(v is not None and v > 0 for v in slopes):
        return (
            "Mixed" if adx is not None and adx >= rules.strong_adx and minus > plus else "Bullish"
        )
    if close < short["value"] < medium["value"] and all(v is not None and v < 0 for v in slopes):
        return (
            "Mixed" if adx is not None and adx >= rules.strong_adx and plus > minus else "Bearish"
        )
    return "Neutral" if close == short["value"] == medium["value"] else "Mixed"


def momentum_status(rsi, histogram, ret):
    if rsi is None or histogram is None or ret is None:
        return "Unavailable"
    if rsi > 50 and histogram > 0 and ret > 0:
        return "Bullish"
    if rsi < 50 and histogram < 0 and ret < 0:
        return "Bearish"
    return "Neutral" if histogram == 0 and ret == 0 else "Mixed"


def confirmed_levels(history, atr, rules=None):
    """Strict two-sided pivots, emitted only after right-hand confirmation exists."""
    rules = rules or AssessmentRules()
    if atr is None or atr <= 0 or len(history) < 21:
        return []
    width, groups = rules.swing_bars, []
    for i in range(max(width, len(history) - rules.level_lookback), len(history) - width):
        for kind, field in (("support", "low"), ("resistance", "high")):
            value = history[i][field]
            neighbours = [history[j][field] for j in range(i - width, i + width + 1) if j != i]
            pivot = (
                all(value < v for v in neighbours)
                if kind == "support"
                else all(value > v for v in neighbours)
            )
            if not pivot:
                continue
            group = next(
                (
                    g
                    for g in groups
                    if g["kind"] == kind
                    and abs(value - median(g["prices"])) <= rules.cluster_atr * atr
                ),
                None,
            )
            if group is None:
                group = {"kind": kind, "prices": [], "indices": [], "pivots": []}
                groups.append(group)
            if group["indices"] and i - group["indices"][-1] < rules.minimum_pivot_spacing:
                continue
            group["prices"].append(value)
            group["indices"].append(i)
            group["pivots"].append(
                {
                    "timestamp": history[i]["timestamp"],
                    "confirmed_at": history[i + width]["timestamp"],
                }
            )
    return [
        {
            "kind": g["kind"],
            "price": median(g["prices"]),
            "touches": len(g["prices"]),
            "confirmed_pivots": g["pivots"],
            "established_at": g["pivots"][-1]["confirmed_at"],
        }
        for g in groups
        if len(g["prices"]) >= rules.minimum_pivots
    ]


def level_analysis(history, atr_series, relative_volume, rules):
    close, previous, atr = history[-1]["close"], history[-2]["close"], atr_series[-2]
    # The event candle cannot create/confirm the level it allegedly breaks.
    levels = confirmed_levels(history[:-1], atr, rules)
    buffer = max((atr or 0) * rules.break_atr, previous * rules.break_price_percent / 100)
    events = []
    for level in levels:
        price = level["price"]
        up, down = previous <= price + buffer < close, previous >= price - buffer > close
        event = (
            "BREAKOUT"
            if level["kind"] == "resistance" and up
            else "BREAKDOWN"
            if level["kind"] == "support" and down
            else None
        )
        level["recently_broken"] = bool(event)
        if event:
            confirmed = (
                atr is not None
                and relative_volume is not None
                and relative_volume >= rules.confirming_volume
            )
            events.append(
                {
                    "type": event,
                    "status": "CONFIRMED_HISTORICAL_EVENT"
                    if confirmed
                    else "UNCONFIRMED_CONDITION",
                    "level": price,
                    "close": close,
                    "buffer": buffer,
                    "relative_volume": relative_volume,
                    "timestamp": history[-1]["timestamp"],
                    "explanation": f"Completed close {close:.2f} crossed {price:.2f} with a {buffer:.2f} buffer; "
                    + (
                        f"volume {relative_volume:.2f}x confirms the historical event."
                        if confirmed
                        else "qualifying ATR/volume confirmation is absent."
                    ),
                }
            )
        elif (
            level["kind"] == "resistance"
            and abs(history[-1]["high"] - price) <= buffer
            and close < price - buffer
        ):
            events.append(
                {
                    "type": "RESISTANCE_REJECTION",
                    "status": "CONFIRMED_HISTORICAL_EVENT",
                    "level": price,
                    "timestamp": history[-1]["timestamp"],
                    "explanation": f"High tested {price:.2f}; close {close:.2f} finished below its buffer.",
                }
            )
        elif level["kind"] == "resistance" and abs(close - price) <= buffer:
            events.append(
                {
                    "type": "RESISTANCE_TEST",
                    "status": "POSSIBLE_SETUP",
                    "level": price,
                    "timestamp": history[-1]["timestamp"],
                    "explanation": f"Completed close {close:.2f} is within {buffer:.2f} of resistance {price:.2f}; no buffered breakout is established.",
                }
            )
    if len(history) >= 3:
        for level in confirmed_levels(history[:-2], atr_series[-3], rules):
            p = level["price"]
            old_buffer = max(
                (atr_series[-3] or 0) * rules.break_atr,
                history[-3]["close"] * rules.break_price_percent / 100,
            )
            if (
                level["kind"] == "resistance"
                and history[-3]["close"] <= p + old_buffer < previous
                and close < p - old_buffer
            ):
                events.append(
                    {
                        "type": "FAILED_BREAKOUT",
                        "status": "CONFIRMED_HISTORICAL_EVENT",
                        "level": p,
                        "timestamp": history[-1]["timestamp"],
                        "explanation": f"Previous close {previous:.2f} broke {p:.2f}; latest close {close:.2f} returned below the level.",
                    }
                )

    def nearest(kind):
        eligible = [
            v
            for v in levels
            if v["kind"] == kind
            and (v["price"] < close if kind == "support" else v["price"] > close)
        ]
        if not eligible:
            return {
                "status": "UNAVAILABLE",
                "reason": "No repeated confirmed swing cluster on this side of the close",
            }
        level = min(eligible, key=lambda v: abs(v["price"] - close))
        return {
            **level,
            "status": "AVAILABLE",
            "distance_price": abs(close - level["price"]),
            "distance_percent": abs(close - level["price"]) / close * 100,
        }

    return {
        "status": "AVAILABLE" if levels else "UNAVAILABLE",
        "reason": None if levels else "Insufficient repeated confirmed pivots or ATR",
        "support": nearest("support"),
        "resistance": nearest("resistance"),
        "levels": levels,
        "lookback_observations": min(len(history) - 1, rules.level_lookback),
        "method": "Strict 2-left/2-right swings; >=2 same-kind pivots >=5 bars apart; median clusters within 0.5 prior ATR",
        "break_buffer": buffer,
    }, events


def benchmark_comparison(history, benchmark, now, rules):
    unavailable = {
        "status": "Unavailable",
        "reason": "Benchmark daily history unavailable",
        "windows": [],
    }
    if not benchmark:
        return unavailable
    try:
        benchmark, _ = prepare_history(benchmark, "NIFTY50", now, rules)
    except (ValueError, KeyError, TypeError):
        return {
            **unavailable,
            "reason": "Benchmark identity, quality or freshness could not be verified",
        }
    if not history[-1].get("source") or history[-1].get("source") != benchmark[-1].get("source"):
        return {**unavailable, "reason": "Benchmark and stock source consistency unverified"}
    if history[-1].get("adjustment_status", "UNVERIFIED") != benchmark[-1].get(
        "adjustment_status", "UNVERIFIED"
    ):
        return {**unavailable, "reason": "Benchmark and stock adjustment bases differ"}
    by_date = {stamp(row).astimezone(IST).date(): row for row in benchmark}
    windows = []
    for n in (1, 5, 20, 60):
        if len(history) < n + 1:
            windows.append(
                {
                    "sessions": n,
                    "status": "UNAVAILABLE",
                    "reason": "Insufficient stock observations",
                }
            )
            continue
        stock = history[-n - 1 :]
        dates = [stamp(row).astimezone(IST).date() for row in stock]
        if dates != [d for d in sorted(by_date) if dates[0] <= d <= dates[-1]]:
            windows.append(
                {
                    "sessions": n,
                    "status": "UNAVAILABLE",
                    "reason": "Trading-session dates do not match exactly; no interpolation",
                }
            )
            continue
        a, b = (
            percent(stock[-1]["close"], stock[0]["close"]),
            percent(by_date[dates[-1]]["close"], by_date[dates[0]]["close"]),
        )
        windows.append(
            {
                "sessions": n,
                "status": "AVAILABLE",
                "start_date": dates[0].isoformat(),
                "end_date": dates[-1].isoformat(),
                "stock_return_percent": a,
                "benchmark_return_percent": b,
                "relative_performance_pp": a - b,
            }
        )
    preferred = next(
        (
            v
            for n in (20, 5, 1, 60)
            for v in windows
            if v["sessions"] == n and v["status"] == "AVAILABLE"
        ),
        None,
    )
    return {
        "status": "Unavailable"
        if preferred is None
        else "Bullish"
        if preferred["relative_performance_pp"] > 0
        else "Bearish"
        if preferred["relative_performance_pp"] < 0
        else "Neutral",
        "benchmark": "NIFTY50",
        "interpretation_window": preferred["sessions"] if preferred else None,
        "source": benchmark[-1].get("source"),
        "windows": windows,
        "reason": None if preferred else "No exactly aligned comparison window",
    }


def assess(history, symbol, *, benchmark_history=None, now=None, rules=None):
    now, rules = now or datetime.now(timezone.utc), rules or AssessmentRules()
    history, quality = prepare_history(history, symbol, now, rules)
    series = compute_indicators_series(history)
    closes = [row["close"] for row in history]
    close, previous, i = closes[-1], closes[-2], len(history) - 1
    mas = moving_average_metrics(series, close, i)
    old_mas = moving_average_metrics(series, previous, i - 1)
    rsi, old_rsi = series["rsi14"][-1], series["rsi14"][-2]
    hist, old_hist = series["macd"]["histogram"][-1], series["macd"]["histogram"][-2]
    adx = {k: v[-1] for k, v in series["adx14"].items()}
    strength = (
        "UNAVAILABLE"
        if adx["adx"] is None
        else "STRONG"
        if adx["adx"] >= rules.strong_adx
        else "WEAK"
        if adx["adx"] < rules.weak_adx
        else "DEVELOPING"
    )
    adx.update(
        strength=strength,
        directional_context="UNAVAILABLE"
        if adx["plus_di"] is None
        else "UPWARD"
        if adx["plus_di"] > adx["minus_di"]
        else "DOWNWARD"
        if adx["minus_di"] > adx["plus_di"]
        else "BALANCED",
    )
    returns = {
        str(n): percent(close, closes[-n - 1]) if len(closes) > n else None for n in (1, 5, 20, 60)
    }
    trend = trend_status(mas, close, adx["adx"], adx["plus_di"], adx["minus_di"], rules)
    momentum = momentum_status(rsi, hist, returns["5"])
    old_adx = {k: v[-2] for k, v in series["adx14"].items()}
    old_trend = trend_status(
        old_mas, previous, old_adx["adx"], old_adx["plus_di"], old_adx["minus_di"], rules
    )
    rv, old_rv = series["relative_volume20"][-1], series["relative_volume20"][-2]
    atr, old_atr = series["atr14"][-1], series["atr14"][-2]
    hv = series["historical_volatility20"][-1]
    baseline_values = [v for v in series["historical_volatility20"][-61:-1] if v is not None]
    baseline = median(baseline_values) if len(baseline_values) == 60 else None
    ratio = hv / baseline if hv is not None and baseline else None
    vol_status = (
        "Unavailable"
        if ratio is None
        else "Elevated"
        if ratio >= rules.elevated_volatility_ratio
        else "Subdued"
        if ratio < rules.subdued_volatility_ratio
        else "Typical"
    )
    sr, events = level_analysis(history, series["atr14"], rv, rules)
    supporting, conflicts, conditions, trend_evidence, momentum_evidence = [], [], [], [], []
    for name, value in mas.items():
        if value["value"] is not None:
            trend_evidence.append(
                f"Close {close:.2f} is {value['distance_percent']:+.2f}% from {name.upper()} {value['value']:.2f}"
                + (
                    f"; average changed {value['change_5_sessions_percent']:+.2f}% over five sessions."
                    if value["change_5_sessions_percent"] is not None
                    else "; five-session slope unavailable."
                )
            )
    if adx["adx"] is not None:
        trend_evidence.append(
            f"ADX14 {adx['adx']:.2f} ({strength.lower()}); +DI {adx['plus_di']:.2f}, -DI {adx['minus_di']:.2f}. Strength is separate from direction."
        )
    if rsi is not None:
        momentum_evidence.append(
            f"Wilder RSI14 {rsi:.2f}"
            + (
                f", previously {old_rsi:.2f} ({rsi - old_rsi:+.2f} points)."
                if old_rsi is not None
                else "; previous value unavailable."
            )
        )
    if hist is not None:
        momentum_evidence.append(
            f"MACD histogram {hist:+.2f}"
            + (
                f", previously {old_hist:+.2f}; {direction(hist, old_hist).lower()}."
                if old_hist is not None
                else "; previous value unavailable."
            )
        )
    for n, value in returns.items():
        if value is not None:
            momentum_evidence.append(f"{n}-session completed-close return {value:+.2f}%.")
    supporting.extend(trend_evidence[:2] if trend == "Bullish" else [])
    supporting.extend(momentum_evidence[:2] if momentum == "Bullish" else [])
    if trend in {"Bearish", "Mixed"}:
        conflicts.extend(trend_evidence[:2])
    if momentum in {"Bearish", "Mixed"}:
        conflicts.extend(momentum_evidence[:2])
    if trend == "Bearish" and (
        (rsi is not None and old_rsi is not None and rsi > old_rsi)
        or (hist is not None and old_hist is not None and hist > old_hist)
    ):
        conflicts.insert(
            0,
            "Momentum is improving while moving-average trend remains bearish; improvement alone does not establish a reversal.",
        )
    if rsi is not None and (rsi >= 70 or rsi <= 30):
        conflicts.append(
            f"RSI14 {rsi:.2f} is {'overbought' if rsi >= 70 else 'oversold'}; this does not guarantee a {'decline' if rsi >= 70 else 'rebound'}."
        )
    volume_evidence = []
    if rv is not None:
        volume_evidence = [
            f"Completed volume {history[-1]['volume']:,.0f} is {rv:.2f}x the preceding 20-session mean (current session excluded); price changed {returns['1']:+.2f}%."
        ]
        if rv < rules.weak_volume and returns["1"] > 0:
            conflicts.append(
                f"Price gained {returns['1']:.2f}% on weak relative volume of {rv:.2f}x."
            )
        elif rv >= rules.confirming_volume:
            (supporting if returns["1"] > 0 else conflicts).extend(volume_evidence)
    relative = benchmark_comparison(history, benchmark_history, now, rules)
    if relative["status"] != "Unavailable":
        selected = next(
            v for v in relative["windows"] if v["sessions"] == relative["interpretation_window"]
        )
        relative_text = f"Over {selected['sessions']} aligned sessions: stock {selected['stock_return_percent']:+.2f}%, Nifty 50 {selected['benchmark_return_percent']:+.2f}%; relative performance {selected['relative_performance_pp']:+.2f} percentage points."
        (supporting if selected["relative_performance_pp"] > 0 else conflicts).append(relative_text)
    else:
        relative_text = relative["reason"]
    relative["sector"] = {
        "status": "UNAVAILABLE",
        "reason": "No verified sector-index mapping with aligned history is configured",
    }
    vol_evidence = []
    if atr is not None:
        vol_evidence.append(
            f"ATR14 {atr:.2f} ({atr / close * 100:.2f}% of close); "
            + (
                f"session change {atr - old_atr:+.2f}."
                if old_atr is not None
                else "previous ATR unavailable."
            )
        )
    if hv is not None:
        vol_evidence.append(
            f"20-return annualized historical volatility {hv:.2f}% (252-session factor)."
            + (
                f" {ratio:.2f}x its preceding 60-observation median."
                if ratio is not None
                else " Insufficient baseline for a volatility regime."
            )
        )
    if vol_status == "Elevated":
        conflicts.extend(vol_evidence)
        if any(v["type"] == "BREAKOUT" for v in events):
            conflicts.append(
                "The historical breakout occurred during elevated volatility; volume confirmation is not a continuation forecast."
            )

    def condition(metric, current, operator, threshold, confirmation, explanation):
        conditions.append(
            {
                "metric": metric,
                "current_value": current,
                "trigger_condition": operator,
                "threshold": threshold,
                "required_confirmation": confirmation,
                "explanation": explanation,
            }
        )

    for name in ("sma20", "sma50"):
        threshold = mas[name]["value"]
        if threshold is None:
            continue
        above = close >= threshold
        condition(
            name,
            close,
            "close_below" if above else "close_above",
            threshold,
            "One completed daily close; recalculate the moving average each session",
            f"A completed close {'below' if above else 'above'} {name.upper()} (currently {threshold:.2f}) would {'weaken' if above else 'improve'} price alignment.",
        )
        old_value = old_mas[name]["value"]
        if old_value is not None and previous <= old_value and close > threshold:
            events.append(
                {
                    "type": "MA_RECOVERY",
                    "metric": name,
                    "status": "CONFIRMED_HISTORICAL_EVENT",
                    "level": threshold,
                    "timestamp": history[-1]["timestamp"],
                    "explanation": f"Close recovered from {previous:.2f} to {close:.2f}, above {name.upper()} {threshold:.2f}.",
                }
            )
    for kind, operator in (("resistance", "close_above"), ("support", "close_below")):
        level = sr[kind]
        if level["status"] == "AVAILABLE":
            threshold = level["price"] + (
                sr["break_buffer"] if kind == "resistance" else -sr["break_buffer"]
            )
            condition(
                kind,
                close,
                operator,
                threshold,
                f"Completed daily close beyond the buffer, with relative volume >= {rules.confirming_volume}x and valid ATR",
                f"Monitor {kind} {level['price']:.2f}; a buffered close {'above' if kind == 'resistance' else 'below'} {threshold:.2f} with volume confirmation would change the level assessment.",
            )
    if hist is not None:
        condition(
            "macd_histogram",
            hist,
            "cross_below" if hist >= 0 else "cross_above",
            0,
            "Completed-session sign crossover, requiring previous and current valid histogram",
            "A MACD/signal crossover changes momentum context; it does not establish a trend reversal.",
        )
    if rsi is not None:
        condition(
            "rsi14",
            rsi,
            "cross_below" if rsi >= 50 else "cross_above",
            50,
            "Two consecutive completed-session RSI observations straddling 50",
            "RSI crossing the documented 50 midpoint changes the momentum balance.",
        )
    if (
        hist is not None
        and old_hist is not None
        and ((old_hist <= 0 < hist) or (old_hist >= 0 > hist))
    ):
        events.append(
            {
                "type": "MACD_CROSSOVER",
                "direction": "UPWARD" if hist > 0 else "DOWNWARD",
                "status": "CONFIRMED_HISTORICAL_EVENT",
                "timestamp": history[-1]["timestamp"],
                "explanation": f"Histogram crossed zero from {old_hist:+.2f} to {hist:+.2f}; momentum crossover, not proof of reversal.",
            }
        )
    for fast, slow in ((20, 50), (50, 200)):
        a, b, pa, pb = (
            mas[f"sma{fast}"]["value"],
            mas[f"sma{slow}"]["value"],
            old_mas[f"sma{fast}"]["value"],
            old_mas[f"sma{slow}"]["value"],
        )
        if None not in (a, b, pa, pb) and ((pa <= pb and a > b) or (pa >= pb and a < b)):
            events.append(
                {
                    "type": "MA_CROSSOVER",
                    "fast": fast,
                    "slow": slow,
                    "direction": "UPWARD" if a > b else "DOWNWARD",
                    "status": "CONFIRMED_HISTORICAL_EVENT",
                    "timestamp": history[-1]["timestamp"],
                    "explanation": f"SMA{fast} crossed SMA{slow} on the latest completed session.",
                }
            )

    def dimension(status, metrics, evidence, explanation, issues=None):
        return {
            "status": status,
            "metrics": metrics,
            "supporting_evidence": evidence,
            "conflicting_evidence": issues or [],
            "explanation": explanation,
            "calculated_at": now.isoformat(),
            "data_availability": "PARTIAL"
            if status == "Unavailable" and evidence
            else "UNAVAILABLE"
            if status == "Unavailable"
            else "AVAILABLE",
        }

    dimensions = {
        "trend": dimension(
            trend,
            {"moving_averages": mas, "adx14": adx, "reference_close": close},
            trend_evidence,
            f"Short/medium-term trend is {trend.lower()}; ADX strength is {strength.lower()}.",
            conflicts[:2] if trend == "Mixed" else [],
        ),
        "momentum": dimension(
            momentum,
            {
                "rsi14": rsi,
                "previous_rsi14": old_rsi,
                "rsi_change": delta(rsi, old_rsi),
                "rsi_direction": direction(rsi, old_rsi),
                "rsi_category": "UNAVAILABLE"
                if rsi is None
                else "OVERBOUGHT"
                if rsi >= 70
                else "OVERSOLD"
                if rsi <= 30
                else "ABOVE_MIDPOINT"
                if rsi > 50
                else "BELOW_MIDPOINT"
                if rsi < 50
                else "MIDPOINT",
                "macd_line": series["macd"]["macd_line"][-1],
                "signal_line": series["macd"]["signal_line"][-1],
                "histogram": hist,
                "previous_histogram": old_hist,
                "histogram_direction": direction(hist, old_hist),
                "returns_percent": returns,
            },
            momentum_evidence,
            f"Momentum is {momentum.lower()}; oscillator improvement is separate from trend reversal.",
        ),
        "volume": dimension(
            "Unavailable"
            if rv is None
            else "Bullish"
            if rv >= rules.confirming_volume and returns["1"] > 0
            else "Bearish"
            if rv >= rules.confirming_volume and returns["1"] < 0
            else "Neutral",
            {
                "relative_volume20": rv,
                "previous_relative_volume20": old_rv,
                "completed_volume": history[-1].get("volume"),
                "baseline_volume20": sum(row["volume"] for row in history[-21:-1]) / 20
                if rv is not None
                else None,
            },
            volume_evidence,
            "Current completed volume / preceding 20-session mean; high volume describes participation, not participant identity.",
        ),
        "volatility": dimension(
            vol_status,
            {
                "atr14": atr,
                "atr_percent": atr / close * 100 if atr is not None else None,
                "previous_atr14": old_atr,
                "atr_change": delta(atr, old_atr),
                "atr_change_percent": percent(atr, old_atr),
                "historical_volatility20_annualized_percent": hv,
                "baseline_median": baseline,
                "baseline_ratio": ratio,
                "annualization_sessions": 252,
                "return_window": 20,
            },
            vol_evidence,
            "Historical variability, not a forecast of direction or range.",
        ),
        "relative_strength": dimension(
            relative["status"],
            relative,
            [relative_text] if relative["status"] != "Unavailable" else [],
            "Stock return minus benchmark return in percentage points; distinct from RSI.",
        ),
    }
    changes = []
    for metric, before, after in (
        ("close", previous, close),
        ("rsi14", old_rsi, rsi),
        ("macd_histogram", old_hist, hist),
        ("relative_volume20", old_rv, rv),
        ("atr14", old_atr, atr),
    ):
        if before is not None and after is not None:
            changes.append(
                {"metric": metric, "previous": before, "current": after, "change": after - before}
            )
    changes.append(
        {
            "metric": "trend_status",
            "previous": old_trend,
            "current": trend,
            "changed": old_trend != trend,
        }
    )
    warmup = {
        "sma20": 20,
        "sma50": 50,
        "sma200": 200,
        "rsi14": 15,
        "macd": 34,
        "adx14": 28,
        "atr14": 14,
        "relative_volume20": 21,
        "historical_volatility20": 21,
        "volatility_regime": 81,
    }
    quality["warmup"] = {
        name: {
            "required": n,
            "available": len(history),
            "status": "AVAILABLE" if len(history) >= n else "UNAVAILABLE",
        }
        for name, n in warmup.items()
    }
    score = (2 if trend == "Bullish" else -2 if trend == "Bearish" else 0) + (
        1 if momentum == "Bullish" else -1 if momentum == "Bearish" else 0
    )
    stance = "Positive setup" if score == 3 else "Caution" if score == -3 else "Mixed signals"
    if trend == "Unavailable" and momentum == "Unavailable":
        stance = "Insufficient data"
    long_ma = mas["sma200"]
    return {
        "symbol": symbol,
        "status": "TECHNICAL_ASSESSMENT",
        "methodology_version": VERSION,
        "stance": stance,
        "summary": f"Completed close {close:.2f}: trend {trend.lower()}, momentum {momentum.lower()}. "
        + (
            f"Five-session return {returns['5']:+.2f}%."
            if returns["5"] is not None
            else "Five-session return unavailable."
        ),
        "supporting_signals": supporting,
        "risks": conflicts,
        "conflicting_evidence": conflicts,
        "what_changes_it": [v["explanation"] for v in conditions],
        "monitoring_conditions": conditions,
        "features_as_of": history[-1]["timestamp"],
        "calculated_at": now.isoformat(),
        "source": history[-1].get("source"),
        "data_status": history[-1].get("data_status"),
        "adjustment_status": history[-1].get("adjustment_status", "UNVERIFIED"),
        "observations": len(history),
        "reference": {
            "close": close,
            "timestamp": history[-1]["timestamp"],
            "session_date": stamp(history[-1]).astimezone(IST).date().isoformat(),
            "currency": history[-1].get("currency"),
            "basis": "COMPLETED_DAILY_CLOSE",
        },
        "instrument": {
            "symbol": symbol,
            "exchange": "BSE" if symbol.endswith(".BO") or symbol.startswith("BSE_") else "NSE",
            "provider_instrument_key": history[-1].get("instrument_id")
            or history[-1].get("provider_instrument_key"),
        },
        "dimensions": dimensions,
        "support_resistance": sr,
        "events": events,
        "research_context": {
            "trader": {
                "priorities": [
                    "trend",
                    "momentum",
                    "volume",
                    "support_resistance",
                    "volatility",
                    "events",
                ],
                "explanation": "Monitor completed-session levels and confirmation conditions.",
            },
            "investor": {
                "long_term_trend": "Unavailable"
                if long_ma["value"] is None
                else "Above SMA200"
                if close > long_ma["value"]
                else "Below SMA200",
                "sma200": long_ma,
                "return60_percent": returns["60"],
                "fundamentals_status": "SEPARATE_OWNED_RESEARCH",
                "news_status": "SEPARATE_SOURCED_NEWS",
                "explanation": "Review imported financial statements and sourced company news in the existing tabs; neither is mixed into this technical score.",
            },
        },
        "previous_session": {
            "timestamp": history[-2]["timestamp"],
            "current_timestamp": history[-1]["timestamp"],
            "changes": changes,
        },
        "data_completeness": quality,
        "thresholds": asdict(rules),
        "indicators": {
            "reference_close": close,
            "sma20": mas["sma20"]["value"],
            "sma50": mas["sma50"]["value"],
            "sma200": long_ma["value"],
            "rsi14": rsi,
            "macd_histogram": hist,
            "momentum5_percent": returns["5"],
        },
        "rule_score": score,
        "score_methodology": "Shortlist only: trend +/-2; momentum +/-1; mixed/neutral/unavailable zero. Range -3..3; positive setup requires both bullish. No probability interpretation.",
        "limitations": quality["warnings"]
        + [
            "No verified sector benchmark; missing data is not interpolated.",
            "Levels and rules are descriptive, not validated predictive strategies.",
            "Live quotes, financial statements and news are not scored.",
        ],
        "notice": "Deterministic technical research, not trained ML or a calibrated probability. Levels and conditions are monitoring references, not price targets or guaranteed trade signals. Fundamentals and news remain separate.",
    }
