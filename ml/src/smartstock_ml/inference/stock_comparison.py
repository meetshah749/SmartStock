"""Pure two-stock scoring with caller-supplied market data."""

import math
from datetime import datetime, timezone
from typing import Any, Dict, List


class StockComparisonModel:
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
        if not prices:
            return 0.0
        if len(prices) < period:
            return sum(prices) / len(prices)
        return sum(prices[-period:]) / period

    def _build_history(self, quote: Dict[str, Any], history: List[Dict[str, Any]]) -> List[float]:
        closes = [
            float(item.get("close", 0.0))
            for item in history
            if isinstance(item, dict) and item.get("close") is not None
        ]
        if len(closes) < 50 or any(not math.isfinite(value) or value <= 0 for value in closes):
            raise ValueError("At least 50 valid historical closes are required for comparison")
        return closes

    def _score_stock(
        self, symbol: str, quote: Dict[str, Any], history: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        closes = self._build_history(quote, history)
        price = float(quote.get("price", closes[-1] if closes else 0.0))
        current_price = price
        rsi = self.calculate_rsi(closes, 14)
        sma20 = self.calculate_sma(closes, 20)
        sma50 = self.calculate_sma(closes, 50)
        momentum_5d = 0.0
        if len(closes) >= 5:
            momentum_5d = ((closes[-1] - closes[-5]) / closes[-5]) * 100 if closes[-5] else 0.0

        change_pct = float(quote.get("change_percent", 0.0))
        volatility = 0.0
        if len(closes) > 1:
            diffs = [abs(closes[i] - closes[i - 1]) for i in range(1, len(closes))]
            volatility = (sum(diffs) / len(diffs)) / max(current_price, 1.0) * 100

        score = 0
        if rsi < 35:
            score += 18
        elif rsi > 70:
            score -= 12

        if sma20 > sma50:
            score += 20
        else:
            score -= 12

        if momentum_5d > 1.5:
            score += 22
        elif momentum_5d < -1.5:
            score -= 18

        if change_pct > 0:
            score += 12
        elif change_pct < 0:
            score -= 10

        if volatility > 4:
            score -= 12

        if score >= 28:
            recommendation = "BUY"
        elif score >= 12:
            recommendation = "HOLD"
        else:
            recommendation = "WAIT"

        return {
            "symbol": symbol.upper(),
            "price": round(current_price, 2),
            "change_percent": round(change_pct, 2),
            "rsi": round(rsi, 2),
            "momentum_5d": round(momentum_5d, 2),
            "sma20": round(sma20, 2),
            "sma50": round(sma50, 2),
            "volatility": round(volatility, 2),
            "score": score,
            "recommendation": recommendation,
            "summary": (
                f"Momentum is {('strong' if momentum_5d > 0 else 'weak')} with RSI {rsi:.1f} and a {('bullish' if sma20 > sma50 else 'bearish')} trend structure."
            ),
        }

    def compare(
        self,
        symbol_a_norm: str,
        quote_a: dict,
        history_a: list,
        symbol_b_norm: str,
        quote_b: dict,
        history_b: list,
    ) -> dict:
        stock_a = self._score_stock(symbol_a_norm, quote_a, history_a)
        stock_b = self._score_stock(symbol_b_norm, quote_b, history_b)

        preferred = max([stock_a, stock_b], key=lambda item: item["score"])
        other = stock_b if preferred["symbol"] == stock_a["symbol"] else stock_a

        if preferred["score"] >= 28:
            decision = "BUY"
        elif preferred["score"] >= 12:
            decision = "HOLD"
        else:
            decision = "WAIT"

        rationale = [
            f"{preferred['symbol']} looks stronger because it has a {preferred['momentum_5d']:+.2f}% 5-day momentum and RSI {preferred['rsi']:.1f}.",
            f"{other['symbol']} is comparatively weaker due to an RSI of {other['rsi']:.1f} and a lower trend score ({other['score']}).",
            f"The recommended stance is {decision}, based on momentum, trend alignment, and recent price movement.",
        ]

        summary = (
            f"{preferred['symbol']} is the better buy candidate right now. It has stronger short-term momentum "
            f"({preferred['momentum_5d']:+.2f}%), better trend posture (SMA20 {preferred['sma20']:.2f} vs SMA50 {preferred['sma50']:.2f}), "
            f"and a {preferred['recommendation']} signal with {preferred['score']} total score compared to {other['symbol']}'s {other['score']}."
        )

        return {
            "preferred_stock": preferred["symbol"],
            "decision": decision,
            "confidence": min(95, max(55, abs(preferred["score"] - other["score"]) * 4 + 60)),
            "summary": summary,
            "rationale": rationale,
            "stocks": [stock_a, stock_b],
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "disclaimer": "This recommendation is an AI-assisted stock comparison for research only and is not personalized financial advice.",
        }
