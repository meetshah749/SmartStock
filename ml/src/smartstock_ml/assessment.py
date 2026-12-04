"""Transparent technical research assessment; no forecasts or trade recommendations."""

import math
from datetime import datetime, timezone

from smartstock_ml.technical_indicators import calculate_sma, compute_indicators_series


def assess(history, symbol):
    if len(history) < 60:
        raise ValueError("At least 60 completed daily observations are required")
    stamps = [datetime.fromisoformat(row["timestamp"].replace("Z", "+00:00")) for row in history]
    if any(t.tzinfo is None or t > datetime.now(timezone.utc) for t in stamps) or any(
        a >= b for a, b in zip(stamps, stamps[1:])
    ):
        raise ValueError("Historical timestamps must be ordered and timezone-aware")
    if (datetime.now(timezone.utc) - stamps[-1]).days > 7:
        raise ValueError("Historical observations are stale")
    closes = [float(row["close"]) for row in history]
    if any(not math.isfinite(x) or x <= 0 for x in closes):
        raise ValueError("Invalid historical closes")
    if any(
        abs(closes[i] / closes[i - 1] - 1) >= 0.25 for i in range(len(closes) - 21, len(closes))
    ):
        raise ValueError("Recent price discontinuity requires review")
    indicators = compute_indicators_series(history)
    latest = indicators["latest"]
    sma20, sma50 = calculate_sma(closes, 20)[-1], calculate_sma(closes, 50)[-1]
    rsi, macd = latest["rsi"], latest["macd_histogram"]
    if any(v is None or not math.isfinite(v) for v in [sma20, sma50, rsi, macd]):
        raise ValueError("Indicator warmup is incomplete")
    close, momentum = closes[-1], (closes[-1] / closes[-6] - 1) * 100
    support, risks, watch = [], [], []
    score = 0
    if close > sma20 > sma50:
        score += 2
        support.append(
            "Latest close is above the 20-session average, which is above the 50-session average."
        )
        watch.append("A close below the 20-session average would weaken this trend setup.")
    elif close < sma20 < sma50:
        score -= 2
        risks.append(
            "Latest close is below the 20-session average, which is below the 50-session average."
        )
        watch.append("Recovery above the moving averages would improve the trend setup.")
    else:
        risks.append("Price and the 20/50-session averages do not form a consistent trend.")
        watch.append("Look for price and both moving averages to align.")
    if 45 <= rsi <= 65:
        score += 1
        support.append(
            f"Wilder RSI (14) is {rsi:.1f}, within this rule's moderate-momentum range (45–65)."
        )
    elif rsi >= 70:
        score -= 1
        risks.append(f"Wilder RSI (14) is {rsi:.1f}; elevated momentum can include reversal risk.")
    elif rsi <= 30:
        risks.append(
            f"Wilder RSI (14) is {rsi:.1f}; oversold conditions do not establish a rebound."
        )
    else:
        risks.append(f"Wilder RSI (14) is {rsi:.1f}, outside the rule's moderate-momentum range.")
    if macd > 0:
        score += 1
        support.append("MACD histogram is positive: the MACD line is above its signal line.")
    elif macd < 0:
        score -= 1
        risks.append("MACD histogram is negative: the MACD line is below its signal line.")
    else:
        risks.append("MACD histogram is flat.")
    if momentum > 1.5:
        score += 1
        support.append(f"Price rose {momentum:.2f}% over five observed sessions.")
    elif momentum < -1.5:
        score -= 1
        risks.append(f"Price fell {abs(momentum):.2f}% over five observed sessions.")
    else:
        risks.append(f"Five-session movement is {momentum:+.2f}%; short-term direction is limited.")
    stance = (
        "Positive setup"
        if score >= 3 and rsi < 70
        else "Caution"
        if score <= -3
        else "Mixed signals"
    )
    summaries = {
        "Positive setup": "Several trend and momentum rules align positively. Worth further research; this is not a purchase recommendation.",
        "Mixed signals": "The indicators do not support a clear directional setup. Review the conflicting evidence before making a decision.",
        "Caution": "Several trend and momentum rules are weak. Reassess the evidence; this alone is not a reason to sell an existing holding.",
    }
    watch.append(
        "New price data can change this assessment. Check fundamentals, company news and your own holding period separately."
    )
    return {
        "symbol": symbol,
        "status": "TECHNICAL_ASSESSMENT",
        "methodology_version": "transparent-technical-v1",
        "stance": stance,
        "summary": summaries[stance],
        "supporting_signals": support,
        "risks": risks,
        "what_changes_it": watch,
        "features_as_of": history[-1]["timestamp"],
        "calculated_at": datetime.now(timezone.utc).isoformat(),
        "source": history[-1].get("source"),
        "data_status": history[-1].get("data_status"),
        "adjustment_status": history[-1].get("adjustment_status", "UNVERIFIED"),
        "observations": len(history),
        "indicators": {
            "reference_close": close,
            "sma20": sma20,
            "sma50": sma50,
            "rsi14": rsi,
            "macd_histogram": macd,
            "momentum5_percent": round(momentum, 2),
        },
        "rule_score": score,
        "notice": "Technical rules only, not trained ML, calibrated probabilities or personalized investment advice. Fundamentals, valuation and news are not scored. Historical adjustment may be unverified.",
    }
