import math
from datetime import datetime, timedelta, timezone

import pytest

from smartstock_ml.predictions import features, infer, labelled_rows, temporal_split, train_dataset
from smartstock_ml.risk import scenario


def test_walk_forward_purges_labels_at_every_boundary():
    from smartstock_ml.predictions import walk_forward_splits

    for horizon in [1, 5, 20]:
        folds = walk_forward_splits(labelled_rows(synthetic_history(), horizon))
        assert len(folds) == 3
        for train, calibration, test in folds:
            assert max(row["label_end_index"] for row in train) < calibration[0]["index"]
            assert max(row["label_end_index"] for row in calibration) < test[0]["index"]
        assert folds[0][0][-1]["index"] < folds[-1][0][-1]["index"]


def test_model_development_rejects_fmp_even_when_claimed_adjusted(tmp_path):
    with pytest.raises(ValueError, match="FMP"):
        train_dataset(
            {
                "source": "FinancialModelingPrep",
                "adjustment_status": "PROVIDER_AUTO_ADJUSTED",
                "instrument_id": "NSE:test",
                "is_fixture": False,
                "history": [],
            },
            tmp_path,
        )


def synthetic_history(length=700):
    result = []
    price = 100
    for index in range(length):
        change = 0.022 * math.sin(index * 0.2) + 0.004 * math.sin(index * 0.07)
        price *= 1 + change
        stamp = datetime(2020, 1, 1, tzinfo=timezone.utc) + timedelta(days=index)
        result.append(
            {
                "timestamp": stamp.isoformat(),
                "open": price,
                "high": price * 1.01,
                "low": price * 0.99,
                "close": price,
                "volume": 1000 + index % 20,
                "source": "EXPLICIT SYNTHETIC FIXTURE",
                "bar_interval": "1d",
                "adjustment_status": "PROVIDER_AUTO_ADJUSTED",
                "data_status": "FIXTURE",
            }
        )
    return result


def test_features_are_causal_and_splits_purge_forward_labels():
    history = synthetic_history()
    assert features(history[:100]) == features(history)[:80]
    for horizon in [1, 5, 20]:
        train, calibration, test = temporal_split(labelled_rows(history, horizon))
        assert max(row["label_end_index"] for row in train) < calibration[0]["index"]
        assert max(row["label_end_index"] for row in calibration) < test[0]["index"]
        assert set(row["label"] for row in train) == {0, 1, 2}


def test_offline_three_candidate_roundtrip_stays_a_fixture(tmp_path):
    pytest.importorskip("sklearn")
    pytest.importorskip("xgboost")
    history = synthetic_history()
    report = train_dataset(
        {
            "source": "EXPLICIT SYNTHETIC FIXTURE",
            "adjustment_status": "PROVIDER_AUTO_ADJUSTED",
            "instrument_id": "fixture-canonical-id",
            "is_fixture": True,
            "history": history,
        },
        tmp_path,
    )
    assert set(report["horizons"]) == {"1", "5", "20"}
    assert report["is_fixture"] is True
    for result in report["horizons"].values():
        assert set(result["metrics"]) == {
            "majority_baseline",
            "momentum_baseline",
            "logistic_regression",
            "random_forest",
            "xgboost",
        }
        assert 0 <= result["metrics"]["logistic_regression"]["balanced_accuracy"] <= 1
    with pytest.raises(ValueError, match="non-fixture"):
        infer(
            tmp_path,
            history,
            instrument_id="fixture-canonical-id",
            source="EXPLICIT SYNTHETIC FIXTURE",
            adjustment_status="PROVIDER_AUTO_ADJUSTED",
        )


def test_current_weight_risk_matches_independent_constant_return_example():
    dates = [f"2024-01-{index:02d}" for index in range(1, 33)]
    series = {"A": {day: 100 * (1.01**index) for index, day in enumerate(dates)}}
    result = scenario(series, {"A": 0.5}, series["A"])
    assert result["scenario_total_return_percent"] == pytest.approx(((1.005**31) - 1) * 100)
    assert result["max_drawdown_percent"] == 0
    assert result["cash_weight"] == 0.5
    assert result["historical_var_95_percent"] == 0
    assert result["beta"] is None
    assert result["sharpe"] is None


def test_risk_complete_case_alignment_and_tail_losses():
    days = [f"session-{index:03d}" for index in range(41)]
    first, second = {}, {}
    a, b = 100, 100
    for index, day in enumerate(days):
        first[day], second[day] = a, b
        a *= 0.9 if index % 10 == 0 else 1.01
        b *= 1.005
    second.pop(days[10])
    result = scenario({"A": first, "B": second}, {"A": 0.5, "B": 0.5})
    assert result["daily_observations"] == 38
    assert result["historical_cvar_95_percent"] >= result["historical_var_95_percent"] >= 0
    assert result["beta"] is None
    with pytest.raises(ValueError):
        scenario({"A": first}, {"A": 1.1})
