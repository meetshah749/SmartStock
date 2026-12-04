import pytest
import app.services.market_data_service as market_data
from app.integrations.market_data.yahoo_provider import YahooFinanceProvider
from app.services.analysis_service import StockComparisonService


def test_market_provider_factory_uses_yahoo_for_live_real_data(monkeypatch):
    monkeypatch.setattr(market_data.settings, "MARKET_DATA_PROVIDER", "yahoo")
    monkeypatch.setattr(market_data, "_singleton_provider", None)

    provider = market_data.get_market_provider()

    assert provider.provider_name() == "Yahoo Finance"
    assert provider.is_live_provider() is False


@pytest.mark.asyncio
async def test_stock_compare_returns_preferred_stock_and_reasoning():
    class Provider:
        async def get_stock_quote(self, symbol):
            return {"price": 159, "change_percent": 1}
        async def get_historical_prices(self, symbol, timeframe):
            return [{"close": 100 + index} for index in range(60)]
    engine = StockComparisonService()
    engine.provider = Provider()
    result = await engine.compare_stocks("RELIANCE", "TCS")

    assert "preferred_stock" in result
    assert result["preferred_stock"] in {"RELIANCE", "TCS"}
    assert len(result["stocks"]) == 2
    assert result["decision"] in {"BUY", "HOLD", "WAIT"}
    assert len(result["rationale"]) >= 2


def test_yahoo_symbol_mapping_supports_broader_nse_and_bse_universe():
    assert YahooFinanceProvider.map_symbol("TATAPOWER") == "TATAPOWER.NS"
    assert YahooFinanceProvider.map_symbol("M&M") == "M&M.NS"
    assert YahooFinanceProvider.map_symbol("TATAPOWER.BO") == "TATAPOWER.BO"


def test_comparison_route_is_not_shadowed(monkeypatch):
    from fastapi.testclient import TestClient
    from app.main import app
    from app.services import stock_analysis_service as predictions
    async def compare(*args):
        return {"preferred_stock": "TCS"}
    monkeypatch.setattr(predictions.comparison_service, "compare_stocks", compare)
    response = TestClient(app).get("/api/v1/stocks/compare?symbol_a=RELIANCE&symbol_b=TCS")
    assert response.status_code == 200
    assert response.json()["preferred_stock"] == "TCS"
