"""Analytics regression tests run independently of FastAPI and database settings."""

from smartstock_ml.technical_indicators import calculate_macd, calculate_rsi, calculate_sma


def test_rsi_uses_latest_window():
    from smartstock_ml.inference.technical_signal import TechnicalSignalModel

    signal_model = TechnicalSignalModel()
    prices = list(range(1, 31)) + list(range(30, 10, -1))
    assert signal_model.calculate_rsi(prices) == calculate_rsi(prices)[-1]
    assert signal_model.calculate_rsi([10] * 50) == 50


def test_technical_indicator_calculations():
    sample_prices = [
        10.0,
        11.0,
        12.0,
        11.5,
        12.5,
        13.0,
        12.8,
        13.5,
        14.0,
        14.5,
        14.2,
        15.0,
        15.5,
        16.0,
        15.8,
        16.5,
    ]
    sma = calculate_sma(sample_prices, 5)
    assert len(sma) == len(sample_prices)
    assert sma[4] == round(sum(sample_prices[:5]) / 5, 2)

    rsi = calculate_rsi(sample_prices, 14)
    assert len(rsi) == len(sample_prices)
    assert rsi[-1] is not None
    assert 0 <= rsi[-1] <= 100

    macd = calculate_macd(sample_prices, 3, 6, 3)
    assert "macd_line" in macd
    assert "histogram" in macd
