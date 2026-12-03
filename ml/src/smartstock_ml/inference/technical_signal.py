"""Deterministic technical rules, not trained ML forecasts."""

import math
from datetime import datetime, timezone
from typing import Any, Dict, List


class TechnicalSignalModel:
    """Rule-based technical signals; scores are not calibrated probabilities."""

    def calculate_rsi(self, prices: List[float], period: int = 14) -> float:
        if len(prices) < period + 1:
            return 50.0
        gains, losses = 0.0, 0.0
        for i in range(len(prices) - period, len(prices)):
            change = prices[i] - prices[i - 1]
            if change > 0:
                gains += change
            else:
                losses += abs(change)
        avg_gain = gains / period
        avg_loss = losses / period
        if avg_loss == 0:
            return 100.0 if avg_gain > 0 else 50.0
        rs = avg_gain / avg_loss
        return round(100.0 - (100.0 / (1.0 + rs)), 2)

    def calculate_sma(self, prices: List[float], period: int) -> float:
        if len(prices) < period:
            return prices[-1] if prices else 100.0
        return sum(prices[-period:]) / period

    def predict(
        self, symbol: str, current_price: float, historical_closes: List[float] = None
    ) -> Dict[str, Any]:
        symbol_upper = symbol.upper()

        if not historical_closes or len(historical_closes) < 50:
            raise ValueError(
                "At least 50 historical closes are required; no synthetic history is substituted"
            )
        if any(not math.isfinite(value) or value <= 0 for value in historical_closes):
            raise ValueError("Historical prices must be finite and positive")

        price = historical_closes[-1]
        rsi = self.calculate_rsi(historical_closes, 14)
        sma20 = self.calculate_sma(historical_closes, 20)
        sma50 = self.calculate_sma(historical_closes, 50)

        # 5-day momentum
        mom5d = (
            ((price - historical_closes[-6]) / historical_closes[-6]) * 100
            if len(historical_closes) >= 6
            else 0.0
        )
        # Volatility
        diffs = [
            abs(historical_closes[i] - historical_closes[i - 1])
            for i in range(1, len(historical_closes))
        ]
        volatility = (sum(diffs) / len(diffs)) / price * 100 if diffs else 1.5

        # Signal scoring algorithm
        score = 0
        factors: List[Dict[str, Any]] = []

        # 1. RSI Indicator Factor
        if rsi < 35:
            score += 35
            factors.append(
                {
                    "name": "RSI Oversold Signal",
                    "impact": "+35%",
                    "direction": "BULLISH",
                    "description": f"RSI level of {rsi:.1f} indicates stock is oversold and due for a technical mean-reversion rebound.",
                }
            )
        elif rsi > 68:
            score -= 35
            factors.append(
                {
                    "name": "RSI Overbought Warning",
                    "impact": "-35%",
                    "direction": "BEARISH",
                    "description": f"RSI level of {rsi:.1f} indicates stock is overbought with elevated risk of profit-taking.",
                }
            )
        else:
            factors.append(
                {
                    "name": "RSI Neutral Zone",
                    "impact": "0%",
                    "direction": "NEUTRAL",
                    "description": f"RSI level at {rsi:.1f} shows balanced buying and selling momentum.",
                }
            )

        # 2. Moving Average Trend (SMA20 vs SMA50)
        if sma20 > sma50:
            score += 30
            factors.append(
                {
                    "name": "Golden Cross Alignment",
                    "impact": "+30%",
                    "direction": "BULLISH",
                    "description": f"20-day SMA (₹{sma20:.2f}) is trending cleanly above 50-day SMA (₹{sma50:.2f}).",
                }
            )
        else:
            score -= 25
            factors.append(
                {
                    "name": "Death Cross Alignment",
                    "impact": "-25%",
                    "direction": "BEARISH",
                    "description": f"20-day SMA (₹{sma20:.2f}) is trading below 50-day SMA (₹{sma50:.2f}).",
                }
            )

        # 3. 5-Day Momentum
        if mom5d > 1.5:
            score += 25
            factors.append(
                {
                    "name": "Positive Short-Term Momentum",
                    "impact": "+25%",
                    "direction": "BULLISH",
                    "description": f"5-day price change of +{mom5d:.2f}% demonstrates strong institutional accumulation.",
                }
            )
        elif mom5d < -1.5:
            score -= 25
            factors.append(
                {
                    "name": "Negative Short-Term Momentum",
                    "impact": "-25%",
                    "direction": "BEARISH",
                    "description": f"5-day price change of {mom5d:.2f}% indicates short-term selling pressure.",
                }
            )
        else:
            factors.append(
                {
                    "name": "Stable Short-Term Range",
                    "impact": "0%",
                    "direction": "NEUTRAL",
                    "description": f"Price is consolidating inside a tight 5-day range ({mom5d:+.2f}%).",
                }
            )

        # Determine Final Signal
        if score >= 25:
            signal = "BULLISH"
            confidence = min(94, 60 + score // 2)
            horizon_1d_delta = 0.008
            horizon_5d_delta = 0.025
            horizon_30d_delta = 0.065
        elif score <= -20:
            signal = "BEARISH"
            confidence = min(92, 60 + abs(score) // 2)
            horizon_1d_delta = -0.007
            horizon_5d_delta = -0.022
            horizon_30d_delta = -0.058
        else:
            signal = "NEUTRAL"
            confidence = 65
            horizon_1d_delta = 0.001
            horizon_5d_delta = 0.005
            horizon_30d_delta = 0.012

        target_1d = round(price * (1 + horizon_1d_delta), 2)
        target_5d = round(price * (1 + horizon_5d_delta), 2)
        target_30d = round(price * (1 + horizon_30d_delta), 2)

        return {
            "symbol": symbol_upper,
            "current_price": price,
            "signal": signal,
            "confidence_percent": confidence,
            "model_type": "technical_rules",
            "confidence_is_calibrated": False,
            "score": score,
            "technical_indicators": {
                "rsi_14": rsi,
                "sma_20": round(sma20, 2),
                "sma_50": round(sma50, 2),
                "momentum_5d_percent": round(mom5d, 2),
                "volatility_percent": round(volatility, 2),
            },
            "price_targets": {
                "target_1d": target_1d,
                "target_5d": target_5d,
                "target_30d": target_30d,
            },
            "feature_attributions": factors,
            "disclaimer": "Rule-based technical illustration, not a trained ML forecast. Scores are not calibrated probabilities and price scenarios are fixed illustrative offsets. For education only.",
            "generated_at": datetime.now(timezone.utc).isoformat(),
        }
