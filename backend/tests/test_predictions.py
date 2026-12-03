import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_ai_prediction_endpoint(monkeypatch):
    from app.services import stock_analysis_service as predictions
    async def history(*args, **kwargs):
        return [{"close": 100 + index} for index in range(60)]
    monkeypatch.setattr(predictions.provider, "get_historical_prices", history)
    response = client.get("/api/v1/stocks/RELIANCE/prediction")
    assert response.status_code == 200
    data = response.json()
    assert data["symbol"] == "RELIANCE"
    assert data["signal"] in ["BULLISH", "BEARISH", "NEUTRAL"]
    assert 0 <= data["confidence_percent"] <= 100
    assert "target_1d" in data["price_targets"]
    assert "target_5d" in data["price_targets"]
    assert "target_30d" in data["price_targets"]
    assert len(data["feature_attributions"]) > 0


def test_ai_prediction_not_found():
    response = client.get("/api/v1/stocks/NONEXISTENT_TICKER_XYZ/prediction")
    assert response.status_code == 404


def test_prediction_does_not_invent_missing_history(monkeypatch):
    from app.services import stock_analysis_service as predictions
    async def history(*args, **kwargs):
        return []
    monkeypatch.setattr(predictions.provider, "get_historical_prices", history)
    assert client.get("/api/v1/stocks/RELIANCE/prediction").status_code == 503


def test_rsi_uses_latest_window():
    from app.services.analysis_service import signal_model
    prices = list(range(1, 31)) + list(range(30, 10, -1))
    assert signal_model.calculate_rsi(prices) == 0
    assert signal_model.calculate_rsi([10] * 50) == 50
