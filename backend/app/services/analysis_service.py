"""Fetch market inputs; delegate numerical analysis to the ML package."""

from app.services.market_data_service import get_market_provider
from smartstock_ml.inference.stock_comparison import StockComparisonModel
from smartstock_ml.inference.technical_signal import TechnicalSignalModel


class StockComparisonService:
    def __init__(self, provider=None):
        self.provider = provider
        self.model = StockComparisonModel()

    async def compare_stocks(self, symbol_a: str, symbol_b: str) -> dict:
        provider = self.provider or get_market_provider()
        first, second = symbol_a.upper(), symbol_b.upper()
        quote_a = await provider.get_stock_quote(first)
        quote_b = await provider.get_stock_quote(second)
        if not quote_a or not quote_b:
            raise ValueError("Both stock symbols must resolve to valid quotes")
        history_a = await provider.get_historical_prices(first, timeframe="3M")
        history_b = await provider.get_historical_prices(second, timeframe="3M")
        return self.model.compare(first, quote_a, history_a, second, quote_b, history_b)


signal_model = TechnicalSignalModel()
comparison_service = StockComparisonService()
