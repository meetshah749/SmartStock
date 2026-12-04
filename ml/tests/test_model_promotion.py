from copy import deepcopy

import pytest

from smartstock_ml.model_promotion import validate_report


def evidence():
    return {
        "is_fixture": False,
        "source": "Policy test evidence only",
        "training_rights_confirmed": True,
        "rights_evidence_url": "https://review.example/rights",
        "adjustment_status": "PROVIDER_AUTO_ADJUSTED",
        "horizons": {
            str(horizon): {
                "purged": True,
                "test_observations": 120,
                "test_class_support": [40, 40, 40],
                "selected": "model",
                "walk_forward": {
                    "model": [
                        {"status": "EVALUATED", "purged": True},
                        {"status": "EVALUATED", "purged": True},
                    ]
                },
                "metrics": {
                    "model": {"balanced_accuracy": 0.5, "log_loss": 0.8},
                    "majority_baseline": {"balanced_accuracy": 0.33, "log_loss": 1.1},
                    "momentum_baseline": {"balanced_accuracy": 0.4, "log_loss": 1.0},
                },
            }
            for horizon in [1, 5, 20]
        },
    }


def test_policy_blocks_fixtures_small_classes_and_baseline_failures():
    report = evidence()
    validate_report(report)
    for key, value in [
        ("test_observations", 99),
        ("test_class_support", [80, 35, 5]),
        ("purged", False),
    ]:
        bad = deepcopy(report)
        bad["horizons"]["5"][key] = value
        with pytest.raises(ValueError):
            validate_report(bad)
    report["is_fixture"] = True
    with pytest.raises(ValueError):
        validate_report(report)
    report = evidence()
    report["horizons"]["20"]["metrics"]["model"]["log_loss"] = 1.01
    with pytest.raises(ValueError):
        validate_report(report)
