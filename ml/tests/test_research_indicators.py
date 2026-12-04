import pytest

from smartstock_ml.technical_indicators import (
    calculate_atr,
    calculate_bollinger,
    calculate_rsi,
    calculate_session_vwap,
    calculate_sma,
    compute_indicators_series,
)


def bar(high, low, close, volume=1, timestamp="2026-12-03T09:15:00+05:30"):
    return dict(high=high, low=low, close=close, volume=volume, timestamp=timestamp)


def test_bollinger_uses_population_deviation_and_warmup():
    result = calculate_bollinger([1, 2, 3, 4], period=3)
    assert result["middle"] == [None, None, 2, 3]
    assert result["upper"][2] == pytest.approx(3.63299, abs=0.0001)
    assert result["lower"][2] == pytest.approx(0.36701, abs=0.0001)


def test_atr_includes_gaps_and_wilder_smoothing():
    # TRs = 2, 4, 3, 5. Seed=(2+4+3)/3=3, next=(3*2+5)/3.
    history = [bar(11, 9, 10), bar(14, 12, 13), bar(13, 10, 11), bar(16, 14, 15)]
    assert calculate_atr(history, 3) == [None, None, 3, 3.6667]
    assert calculate_atr(history[:3], 3) == calculate_atr(history, 3)[:3]


def test_vwap_resets_sessions_and_refuses_daily_or_incomplete_volume():
    history = [
        bar(12, 8, 10, 2),
        bar(24, 16, 20, 1),
        bar(40, 20, 30, 0, "2026-12-04T09:15:00+05:30"),
        bar(40, 20, 30, 3, "2026-12-04T09:20:00+05:30"),
    ]
    assert calculate_session_vwap(history) == [None] * 4
    assert calculate_session_vwap(history, intraday=True) == [10, 13.3333, None, 30]
    history[1]["volume"] = None
    assert calculate_session_vwap(history, intraday=True) == [10, None, None, 30]


def test_empty_and_warmup_are_unavailable_flat_rsi_is_neutral():
    result = compute_indicators_series([])
    assert result["latest"]["rsi"] is None
    assert result["latest"]["macd_histogram"] is None
    assert result["latest"]["macd_status"] == "UNAVAILABLE"
    assert compute_indicators_series([bar(11, 9, 10)])["latest"]["rsi"] is None
    assert calculate_rsi([10] * 20)[-1] == 50
    assert calculate_rsi(list(range(1, 21)))[-1] == 100
    assert calculate_rsi(list(range(20, 0, -1)))[-1] == 0


@pytest.mark.parametrize("period", [0, -1, True, 1.5])
def test_invalid_periods_rejected(period):
    with pytest.raises(ValueError):
        calculate_sma([1, 2], period)
    with pytest.raises(ValueError):
        calculate_atr([], period)


def test_backtesting_and_research_share_bands_and_atr():
    from smartstock_ml.backtesting.engine import _indicator_series

    history = [bar(110 + index, 90 + index, 100 + index) for index in range(30)]
    backtest = _indicator_series(history)
    research = compute_indicators_series(history)
    assert backtest["ATR"] == research["atr14"]
    assert backtest["BOLLINGER_UPPER"] == research["bollinger20"]["upper"]
