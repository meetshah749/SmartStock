"""Deterministic mathematical and event fixtures. No API, clock or model dependency."""

import math
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from statistics import stdev

import pytest

from smartstock_ml.assessment import AssessmentRules, assess, confirmed_levels, level_analysis
from smartstock_ml.technical_indicators import (
    calculate_adx,
    calculate_atr,
    calculate_historical_volatility,
    calculate_macd,
    calculate_relative_volume,
    calculate_rsi,
)

NOW = datetime(2026, 12, 5, 10, tzinfo=timezone.utc)


def candles(closes=None, n=230):
    closes = closes if closes is not None else [100 + i * 0.1 + math.sin(i / 3) for i in range(n)]
    days, day = [], NOW.date() - timedelta(days=1)
    while len(days) < len(closes):
        if day.weekday() < 5:
            days.append(day)
        day -= timedelta(days=1)
    return [
        dict(
            timestamp=f"{day}T00:00:00+05:30",
            open=value,
            high=value + 1,
            low=value - 1,
            close=value,
            volume=100,
            source="Explicit mathematical fixture",
            currency="INR",
            data_status="DEVELOPMENT DATA",
            bar_interval="1d",
            adjustment_status="UNVERIFIED",
        )
        for day, value in zip(reversed(days), closes)
    ]


def test_wilder_rsi_book_example_and_consistent_legacy_path():
    # Wilder's first 14 differences: gains 3.34, losses 1.40.
    prices = [
        44.34,
        44.09,
        44.15,
        43.61,
        44.33,
        44.83,
        45.10,
        45.42,
        45.84,
        46.08,
        45.89,
        46.03,
        45.61,
        46.28,
        46.28,
    ]
    assert calculate_rsi(prices)[:14] == [None] * 14
    assert calculate_rsi(prices)[14] == pytest.approx(100 - 100 / (1 + 3.34 / 1.40), abs=0.005)
    from smartstock_ml.inference.technical_signal import TechnicalSignalModel

    assert TechnicalSignalModel().calculate_rsi(prices) == calculate_rsi(prices)[-1]


def test_macd_linear_series_has_analytical_seven_unit_spread_and_zero_histogram():
    result = calculate_macd([10 + i for i in range(60)])
    assert result["macd_line"][:25] == [None] * 25
    assert result["signal_line"][:33] == [None] * 33
    assert result["macd_line"][25:] == [7] * 35
    assert result["signal_line"][33:] == [7] * 27
    assert result["histogram"][33:] == [0] * 27


def test_adx_wilder_seed_and_smoothing_by_hand():
    result = calculate_adx(candles([10, 12, 11, 13, 12]), period=2)
    # DM seed at index 1: +DM=2, -DM=0, TR=3. Next smoothed
    # DM=(1,1), TR=3.5 => DX=0. Then DM=(2.5,.5) => DX=200/3.
    assert result["plus_di"][2] == pytest.approx(100 / 3.5)
    assert result["minus_di"][2] == pytest.approx(100 / 3.5)
    assert result["adx"][:3] == [None] * 3
    assert result["adx"][3] == pytest.approx(100 / 3)
    assert result["adx"][4] == pytest.approx(50 / 3)
    rising = calculate_adx(candles([100 + i for i in range(45)]))
    falling = calculate_adx(candles([200 - i for i in range(45)]))
    assert rising["adx"][:27] == [None] * 27
    assert rising["adx"][-1] == falling["adx"][-1] == 100
    assert rising["plus_di"][-1] == 50
    assert rising["minus_di"][-1] == 0
    assert falling["minus_di"][-1] == 50
    assert calculate_adx(candles([100] * 40))["adx"][-1] == 0


def test_atr_seed_and_smoothing_preserve_existing_convention():
    bars = candles([10, 12, 11, 13, 12])
    # First TR is high-low=2; next TR=3 => ATR2 seed 2.5.
    assert calculate_atr(bars, 2) == [None, 2.5, 2.25, 2.625, 2.3125]
    assert calculate_atr(candles([100] * 13)) == [None] * 13


def test_relative_volume_excludes_current_and_never_fills_missing_or_zero_baseline():
    bars = candles([100] * 21)
    bars[-1]["volume"] = 1000
    assert calculate_relative_volume(bars)[-1] == 10
    assert calculate_relative_volume(bars)[:20] == [None] * 20
    bars[0]["volume"] = None
    assert calculate_relative_volume(bars)[-1] is None
    for row in bars:
        row["volume"] = 0
    assert calculate_relative_volume(bars)[-1] is None


def test_historical_volatility_sample_returns_and_units():
    prices = [100, 110, 99]
    expected = stdev([math.log(1.1), math.log(0.9)]) * math.sqrt(252) * 100
    assert calculate_historical_volatility(prices, 2) == [None, None, pytest.approx(expected)]
    assert calculate_historical_volatility([100] * 21)[-1] == 0


def range_candles():
    # Repeated strict swing lows/highs at 94/106, >=5 bars apart.
    pattern = [100, 102, 105, 102, 100, 98, 95, 98]
    return candles(pattern * 10)


def test_levels_require_repeated_confirmed_pivots_and_never_future_confirmation():
    bars = range_candles()
    levels = confirmed_levels(bars, 3)
    assert {v["price"] for v in levels} == {94, 106}
    assert all(v["touches"] >= 2 for v in levels)
    prefix = bars[:21]
    before = deepcopy(confirmed_levels(prefix, 3))
    bars[-1]["high"] = 10000
    assert confirmed_levels(prefix, 3) == before
    assert all(
        p["confirmed_at"] <= prefix[-1]["timestamp"]
        for level in before
        for p in level["confirmed_pivots"]
    )
    # The second high pivot at index 10 cannot be used at index 11.
    assert not any(v["kind"] == "resistance" for v in confirmed_levels(range_candles()[:12], 3))
    assert confirmed_levels(candles([100 + i for i in range(80)]), 3) == []


@pytest.mark.parametrize("close,event", [(110, "BREAKOUT"), (90, "BREAKDOWN")])
def test_breaks_require_prior_levels_buffer_and_qualifying_volume(close, event):
    bars = range_candles()
    bars[-1].update(open=close, close=close, high=close + 1, low=close - 1)
    sr, events = level_analysis(bars, [3] * len(bars), 2, AssessmentRules())
    found = next(v for v in events if v["type"] == event)
    assert found["status"] == "CONFIRMED_HISTORICAL_EVENT"
    assert found["level"] == (106 if close > 100 else 94)
    assert found["buffer"] == 0.75
    assert any(level["recently_broken"] for level in sr["levels"])
    _, weak_events = level_analysis(bars, [3] * len(bars), 0.5, AssessmentRules())
    assert next(v for v in weak_events if v["type"] == event)["status"] == "UNCONFIRMED_CONDITION"
    bars[-1].update(open=106.2, close=106.2, high=107, low=105)
    assert not any(
        v["type"] == "BREAKOUT"
        for v in level_analysis(bars, [3] * len(bars), 2, AssessmentRules())[1]
    )


def test_failed_breakout_and_resistance_rejection():
    bars = range_candles()
    bars[-2].update(open=110, close=110, high=111, low=109)
    bars[-1].update(open=104, close=104, high=106, low=103)
    events = level_analysis(bars, [3] * len(bars), 2, AssessmentRules())[1]
    assert {v["type"] for v in events} >= {"FAILED_BREAKOUT", "RESISTANCE_REJECTION"}


def test_second_pivot_is_not_usable_until_two_right_bars_complete():
    bars = candles([100] * 40)
    bars[23]["high"] = bars[31]["high"] = 106
    assert confirmed_levels(bars[:33], 3) == []
    levels = confirmed_levels(bars[:34], 3)
    assert len(levels) == 1 and levels[0]["touches"] == 2
    assert levels[0]["established_at"] == bars[33]["timestamp"]


def test_near_resistance_is_only_a_possible_setup():
    bars = range_candles()
    bars[-1].update(open=106.2, close=106.2, high=107, low=105)
    events = level_analysis(bars, [3] * len(bars), 2, AssessmentRules())[1]
    assert next(v for v in events if v["type"] == "RESISTANCE_TEST")["status"] == "POSSIBLE_SETUP"


def test_benchmark_identity_and_adjustment_basis_are_not_assumed():
    bars = candles()
    wrong = candles()
    for row in wrong:
        row["instrument_id"] = "NSE_EQ|WRONG_INSTRUMENT"
    assert (
        assess(bars, "TCS", benchmark_history=wrong, now=NOW)["dimensions"]["relative_strength"][
            "status"
        ]
        == "Unavailable"
    )
    for row in wrong:
        row.pop("instrument_id")
        row["adjustment_status"] = "PROVIDER_AUTO_ADJUSTED"
    assert (
        "adjustment bases differ"
        in assess(bars, "TCS", benchmark_history=wrong, now=NOW)["dimensions"]["relative_strength"][
            "metrics"
        ]["reason"]
    )


def test_structured_values_returns_warmup_and_previous_session():
    bars = candles()
    result = assess(bars, "TCS", now=NOW)
    previous = assess(bars[:-1], "TCS", now=NOW)
    assert result["indicators"]["sma200"] == round(
        sum(row["close"] for row in bars[-200:]) / 200, 2
    )
    assert result["dimensions"]["momentum"]["metrics"]["returns_percent"]["60"] == pytest.approx(
        (bars[-1]["close"] / bars[-61]["close"] - 1) * 100
    )
    change = next(v for v in result["previous_session"]["changes"] if v["metric"] == "rsi14")
    assert change["previous"] == previous["indicators"]["rsi14"]
    assert change["current"] == result["indicators"]["rsi14"]
    for condition in result["monitoring_conditions"]:
        assert condition["threshold"] is not None and condition["required_confirmation"]
    assert assess(bars[-199:], "TCS", now=NOW)["indicators"]["sma200"] is None
    partial = assess(bars[-10:], "TCS", now=NOW)
    assert partial["stance"] == "Insufficient data"
    assert partial["dimensions"]["momentum"]["metrics"]["rsi14"] is None
    assert not partial["monitoring_conditions"]


def test_bearish_trend_with_improving_momentum_is_explicit_conflict():
    bars = candles([200 - i * 0.3 for i in range(90)] + [173.4, 173.8, 174.2])
    result = assess(bars, "TCS", now=NOW)
    assert result["dimensions"]["trend"]["status"] == "Bearish"
    assert result["dimensions"]["momentum"]["metrics"]["rsi_direction"] == "IMPROVING"
    assert any("does not establish a reversal" in v for v in result["risks"])


def test_rising_price_on_low_volume_and_relative_underperformance():
    bars = candles([100 + i * 0.1 for i in range(90)])
    bars[-1]["volume"] = 50
    benchmark = candles([100 + i * 0.3 for i in range(90)])
    result = assess(bars, "TCS", benchmark_history=benchmark, now=NOW)
    assert any("weak relative volume" in v for v in result["risks"])
    relative = result["dimensions"]["relative_strength"]["metrics"]
    assert relative["status"] == "Bearish"
    window = next(v for v in relative["windows"] if v["sessions"] == 20)
    assert (
        window["relative_performance_pp"]
        == window["stock_return_percent"] - window["benchmark_return_percent"]
    )
    del benchmark[-4]
    relative = assess(bars, "TCS", benchmark_history=benchmark, now=NOW)["dimensions"][
        "relative_strength"
    ]["metrics"]
    assert next(v for v in relative["windows"] if v["sessions"] == 20)["status"] == "UNAVAILABLE"
    assert (
        assess(bars, "TCS", now=NOW)["dimensions"]["relative_strength"]["status"] == "Unavailable"
    )


@pytest.mark.parametrize(
    "mutation",
    [
        "duplicate",
        "order",
        "ohlc",
        "negative_volume",
        "currency",
        "identity",
        "discontinuity",
        "intraday",
    ],
)
def test_invalid_history_is_not_silently_repaired(mutation):
    bars = candles()
    if mutation == "duplicate":
        bars.insert(-1, bars[-2])
    if mutation == "order":
        bars.reverse()
    if mutation == "ohlc":
        bars[-1]["high"] = bars[-1]["low"] - 1
    if mutation == "negative_volume":
        bars[-1]["volume"] = -1
    if mutation == "currency":
        bars[-1]["currency"] = "USD"
    if mutation == "identity":
        bars[-1]["symbol"] = "INFY"
    if mutation == "discontinuity":
        for key in ("open", "high", "low", "close"):
            bars[-1][key] *= 0.5
    if mutation == "intraday":
        bars[-1]["bar_interval"] = "5m"
    with pytest.raises(ValueError):
        assess(bars, "TCS", now=NOW)


def test_incomplete_today_is_excluded_weekends_are_not_missing_and_staleness_is_explicit():
    bars = candles()
    today = dict(
        bars[-1], timestamp="2026-12-05T00:00:00+05:30", close=123, open=123, high=124, low=122
    )
    result = assess(bars + [today], "TCS", now=NOW)
    assert result["reference"]["timestamp"] == bars[-1]["timestamp"]
    assert result["data_completeness"]["excluded_incomplete"] == 1
    assert result["data_completeness"]["unverified_weekday_gaps"] == []
    del bars[-3]  # Unknown weekday could be a holiday; do not label it a missing exchange session.
    assert len(assess(bars, "TCS", now=NOW)["data_completeness"]["unverified_weekday_gaps"]) == 1
    with pytest.raises(ValueError, match="stale"):
        assess(bars, "TCS", now=NOW + timedelta(days=10))
