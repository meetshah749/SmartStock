"""Offline causal three-class evaluation; runtime inference requires a trusted manifest."""

import argparse
import hashlib
import json
import math
import statistics
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path

from smartstock_ml.technical_indicators import calculate_atr, calculate_rsi

FEATURES = [
    "return_1",
    "return_5",
    "return_20",
    "rsi14",
    "sma20_distance",
    "atr14_ratio",
    "volume_ratio",
    "volatility20",
]
LABELS = ["Down", "Neutral", "Up"]
SCHEMA_VERSION = "causal-daily-v1"


def features(history):
    if len(history) < 21:
        raise ValueError("At least 21 chronological daily bars are required")
    stamps = [
        datetime.fromisoformat(str(row["timestamp"]).replace("Z", "+00:00")) for row in history
    ]
    if any(stamp.tzinfo is None for stamp in stamps) or any(
        a >= b for a, b in zip(stamps, stamps[1:])
    ):
        raise ValueError("Bars must have strictly increasing timezone-aware timestamps")
    closes = [float(row["close"]) for row in history]
    volumes = [float(row["volume"]) for row in history]
    if any(not math.isfinite(value) or value <= 0 for value in closes) or any(
        not math.isfinite(value) or value < 0 for value in volumes
    ):
        raise ValueError("Invalid prices or volumes")
    rsi, atr = calculate_rsi(closes), calculate_atr(history)
    result = []
    for index in range(20, len(closes)):
        window = closes[index - 19 : index + 1]
        average_volume = sum(volumes[index - 19 : index + 1]) / 20
        if atr[index] is None or rsi[index] is None or average_volume <= 0:
            continue
        returns = [closes[j] / closes[j - 1] - 1 for j in range(index - 19, index + 1)]
        values = [closes[index] / closes[index - lag] - 1 for lag in (1, 5, 20)] + [
            rsi[index] / 100,
            closes[index] / (sum(window) / 20) - 1,
            atr[index] / closes[index],
            volumes[index] / average_volume,
            statistics.pstdev(returns),
        ]
        if all(math.isfinite(value) for value in values):
            result.append(
                {"index": index, "timestamp": stamps[index].isoformat(), "values": values}
            )
    return result


def labelled_rows(history, horizon, threshold=0.01):
    if horizon not in (1, 5, 20) or not 0 < threshold < 1:
        raise ValueError("Supported horizons are 1/5/20 sessions with a positive return threshold")
    result = []
    for row in features(history):
        end = row["index"] + horizon
        if end >= len(history):
            continue
        change = float(history[end]["close"]) / float(history[row["index"]]["close"]) - 1
        result.append(
            {
                **row,
                "label_end_index": end,
                "label": 2 if change > threshold else 0 if change < -threshold else 1,
            }
        )
    return result


def temporal_split(rows):
    if len(rows) < 150:
        raise ValueError("At least 150 labelled observations are required")
    calibration_start, test_start = int(len(rows) * 0.6), int(len(rows) * 0.8)
    train = [
        row
        for row in rows[:calibration_start]
        if row["label_end_index"] < rows[calibration_start]["index"]
    ]
    calibration = [
        row
        for row in rows[calibration_start:test_start]
        if row["label_end_index"] < rows[test_start]["index"]
    ]
    test = rows[test_start:]
    if min(map(len, (train, calibration, test))) < 20:
        raise ValueError("Insufficient observations after horizon purging")
    return train, calibration, test


def evaluate(y, probabilities):
    import numpy as np
    from sklearn.metrics import balanced_accuracy_score, f1_score, log_loss

    probabilities = np.asarray(probabilities, dtype=float)
    predicted = probabilities.argmax(axis=1)
    one_hot = np.eye(3)[y]
    return {
        "balanced_accuracy": float(balanced_accuracy_score(y, predicted)),
        "macro_f1": float(
            f1_score(y, predicted, labels=[0, 1, 2], average="macro", zero_division=0)
        ),
        "log_loss": float(log_loss(y, probabilities, labels=[0, 1, 2])),
        "multiclass_brier": float(np.mean(np.sum((probabilities - one_hot) ** 2, axis=1))),
        "observations": len(y),
    }


def walk_forward_splits(rows, folds=3):
    """Expanding train/calibration windows; label horizons purge both boundaries."""
    if folds < 2 or folds > 5 or len(rows) < 250:
        raise ValueError("Walk-forward requires250 labelled observations and2–5 folds")
    first_test = len(rows) // 2
    size = (len(rows) - first_test) // folds
    result = []
    for fold in range(folds):
        start = first_test + fold * size
        end = len(rows) if fold == folds - 1 else start + size
        calibration_start = int(start * 0.75)
        train = [
            row
            for row in rows[:calibration_start]
            if row["label_end_index"] < rows[calibration_start]["index"]
        ]
        calibration = [
            row
            for row in rows[calibration_start:start]
            if row["label_end_index"] < rows[start]["index"]
        ]
        test = rows[start:end]
        if min(map(len, [train, calibration, test])) < 20:
            raise ValueError("Insufficient observations after walk-forward horizon purging")
        result.append((train, calibration, test))
    return result


def walk_forward_evaluate(history, horizon, model_factory):
    import numpy as np
    from sklearn.calibration import CalibratedClassifierCV
    from sklearn.frozen import FrozenEstimator

    output = []
    for train, calibration, test in walk_forward_splits(labelled_rows(history, horizon)):
        row = {
            "train_end": train[-1]["timestamp"],
            "calibration_start": calibration[0]["timestamp"],
            "calibration_end": calibration[-1]["timestamp"],
            "test_start": test[0]["timestamp"],
            "test_end": test[-1]["timestamp"],
            "purged": True,
        }
        if any(
            {item["label"] for item in part} != {0, 1, 2} for part in [train, calibration, test]
        ):
            output.append({**row, "status": "INSUFFICIENT_CLASS_SUPPORT", "metrics": None})
            continue
        model = model_factory()
        model.fit(
            np.array([item["values"] for item in train]),
            np.array([item["label"] for item in train]),
        )
        calibrated = CalibratedClassifierCV(FrozenEstimator(model), method="sigmoid")
        calibrated.fit(
            np.array([item["values"] for item in calibration]),
            np.array([item["label"] for item in calibration]),
        )
        output.append(
            {
                **row,
                "status": "EVALUATED",
                "metrics": evaluate(
                    [item["label"] for item in test],
                    calibrated.predict_proba(np.array([item["values"] for item in test])),
                ),
            }
        )
    return output


def train_dataset(dataset, output, *, include_lightgbm=False, walk_forward=True):
    import joblib
    import numpy as np
    import sklearn
    from sklearn.calibration import CalibratedClassifierCV
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.frozen import FrozenEstimator
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    from xgboost import XGBClassifier

    required = ["source", "adjustment_status", "instrument_id", "is_fixture", "history"]
    if (
        any(key not in dataset for key in required)
        or dataset["adjustment_status"] != "PROVIDER_AUTO_ADJUSTED"
    ):
        raise ValueError(
            "Explicit adjusted-data provenance and fixture classification are required"
        )
    history = dataset["history"]
    if "financialmodelingprep" in dataset["source"].lower() or "fmp" in dataset["source"].lower():
        raise ValueError("FMP personal-use terms prohibit model training/evaluation")
    if not dataset["is_fixture"] and (
        dataset.get("training_rights_confirmed") is not True
        or not str(dataset.get("rights_evidence_url", "")).startswith("https://")
    ):
        raise ValueError("Real training requires confirmed model-development rights and evidence")
    if any(
        not isinstance(dataset.get(key), str) or not dataset[key].strip()
        for key in ["source", "instrument_id"]
    ):
        raise ValueError("Nonempty source and canonical provider identity are required")
    if not isinstance(dataset["is_fixture"], bool) or (
        not dataset["is_fixture"] and any(row.get("data_status") != "HISTORICAL" for row in history)
    ):
        raise ValueError("Fixture provenance must be explicit and cannot be activated as real data")
    if any(
        row.get("source") != dataset["source"]
        or row.get("bar_interval") != "1d"
        or row.get("adjustment_status") != dataset["adjustment_status"]
        for row in history
    ):
        raise ValueError("Training requires one source of explicitly daily bars")
    stamps = [datetime.fromisoformat(row["timestamp"].replace("Z", "+00:00")) for row in history]
    if any(stamp.tzinfo is None or stamp > datetime.now(timezone.utc) for stamp in stamps):
        raise ValueError("Training cannot use future-dated bars")
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    dataset_hash = hashlib.sha256(json.dumps(dataset, sort_keys=True).encode()).hexdigest()
    report = {
        "schema": SCHEMA_VERSION,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "dataset_sha256": dataset_hash,
        "source": dataset["source"],
        "adjustment_status": dataset["adjustment_status"],
        "instrument_id": dataset["instrument_id"],
        "is_fixture": bool(dataset["is_fixture"]),
        "training_rights_confirmed": dataset.get("training_rights_confirmed", False),
        "rights_evidence_url": dataset.get("rights_evidence_url"),
        "features": FEATURES,
        "labels": LABELS,
        "threshold": 0.01,
        "library_versions": {
            "scikit-learn": sklearn.__version__,
            **{name: version(name) for name in ["numpy", "xgboost", "joblib"]},
        },
        "horizons": {},
    }
    if include_lightgbm:
        report["library_versions"]["lightgbm"] = version("lightgbm")
    for horizon in (1, 5, 20):
        train, calibration, test = temporal_split(labelled_rows(history, horizon))
        x_train, y_train = (
            np.asarray([row["values"] for row in train]),
            np.asarray([row["label"] for row in train]),
        )
        x_cal, y_cal = (
            np.asarray([row["values"] for row in calibration]),
            np.asarray([row["label"] for row in calibration]),
        )
        x_test, y_test = (
            np.asarray([row["values"] for row in test]),
            np.asarray([row["label"] for row in test]),
        )
        if set(y_train) != {0, 1, 2} or set(y_cal) != {0, 1, 2}:
            raise ValueError(
                f"All classes must occur in training/calibration for horizon {horizon}"
            )
        majority = int(np.bincount(y_train, minlength=3).argmax())
        baseline_probs = np.full((len(test), 3), 0.01)
        baseline_probs[:, majority] = 0.98
        momentum = np.array(
            [2 if row["values"][1] > 0.01 else 0 if row["values"][1] < -0.01 else 1 for row in test]
        )
        momentum_probs = np.full((len(test), 3), 0.01)
        momentum_probs[np.arange(len(test)), momentum] = 0.98
        candidates = {
            "logistic_regression": make_pipeline(
                StandardScaler(), LogisticRegression(max_iter=1000, random_state=42)
            ),
            "random_forest": RandomForestClassifier(
                n_estimators=200, max_depth=6, min_samples_leaf=10, random_state=42, n_jobs=1
            ),
            "xgboost": XGBClassifier(
                n_estimators=150,
                max_depth=3,
                learning_rate=0.05,
                objective="multi:softprob",
                num_class=3,
                eval_metric="mlogloss",
                random_state=42,
                n_jobs=1,
            ),
        }
        if include_lightgbm:
            from lightgbm import LGBMClassifier

            candidates["lightgbm"] = LGBMClassifier(
                n_estimators=150,
                max_depth=3,
                num_leaves=7,
                learning_rate=0.05,
                random_state=42,
                n_jobs=1,
                verbosity=-1,
            )
        results = {
            "majority_baseline": evaluate(y_test, baseline_probs),
            "momentum_baseline": evaluate(y_test, momentum_probs),
        }
        artifacts = {}
        for name, model in candidates.items():
            model.fit(x_train, y_train)
            calibrated = CalibratedClassifierCV(FrozenEstimator(model), method="sigmoid")
            calibrated.fit(x_cal, y_cal)
            results[name] = evaluate(y_test, calibrated.predict_proba(x_test))
            filename = f"{horizon}-{name}-{dataset_hash[:12]}.joblib"
            path = output / filename
            joblib.dump(
                {"model": calibrated, "base_model": model, "background": x_train[:100]}, path
            )
            artifacts[name] = {
                "file": filename,
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            }
        # Selection uses calibration metrics, never the held-out test scores.
        calibration_losses = {}
        for name, artifact in artifacts.items():
            fitted = joblib.load(output / artifact["file"])["model"]
            calibration_losses[name] = evaluate(y_cal, fitted.predict_proba(x_cal))["log_loss"]
        selected = min(calibration_losses, key=calibration_losses.get)
        from sklearn.base import clone

        walk_forward_results = {}
        if walk_forward:
            for name, candidate in candidates.items():
                try:
                    walk_forward_results[name] = walk_forward_evaluate(
                        history, horizon, lambda candidate=candidate: clone(candidate)
                    )
                except ValueError as error:
                    walk_forward_results[name] = {
                        "status": "INSUFFICIENT_HISTORY",
                        "notice": str(error),
                    }
        report["horizons"][str(horizon)] = {
            "metrics": results,
            "selected": selected,
            "artifacts": artifacts,
            "selection": "Calibration log loss; held-out test is reporting only",
            "train_end": train[-1]["timestamp"],
            "calibration_start": calibration[0]["timestamp"],
            "calibration_end": calibration[-1]["timestamp"],
            "test_start": test[0]["timestamp"],
            "test_end": test[-1]["timestamp"],
            "purged": True,
            "walk_forward": walk_forward_results,
            "test_observations": len(test),
            "test_class_support": [int(sum(y_test == label)) for label in range(3)],
            "data_as_of": history[-1]["timestamp"],
        }
    # No manifest is written until all requested horizons have succeeded.
    temporary = output / "manifest.pending.json"
    temporary.write_text(json.dumps(report, indent=2), encoding="utf-8")
    temporary.replace(output / "manifest.json")
    return report


def infer(
    directory, history, *, instrument_id, source, adjustment_status, horizon=5, max_age_days=30
):
    import joblib
    import numpy as np

    root = Path(directory).resolve()
    report = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    if (
        report.get("is_fixture")
        or report.get("schema") != SCHEMA_VERSION
        or report.get("instrument_id") != instrument_id
    ):
        raise ValueError("No eligible non-fixture model for this instrument/schema")
    if not history or any(
        row.get("source") != source
        or row.get("adjustment_status") != adjustment_status
        or row.get("bar_interval") != "1d"
        or row.get("data_status") != "HISTORICAL"
        for row in history
    ):
        raise ValueError("Inference requires consistent sourced adjusted daily historical bars")
    from smartstock_ml.model_promotion import check_promotion

    check_promotion(root, report)
    if report.get("source") != source or report.get("adjustment_status") != adjustment_status:
        raise ValueError("Inference source/adjustment differs from evaluated data")
    created = datetime.fromisoformat(report["created_at"])
    if created.tzinfo is None or created > datetime.now(timezone.utc):
        raise ValueError("Invalid model creation timestamp")
    if any(version(name) != expected for name, expected in report["library_versions"].items()):
        raise ValueError("Model runtime differs from evaluated library versions")
    if (datetime.now(timezone.utc) - created).total_seconds() > max_age_days * 86400:
        raise ValueError("Model artifact is stale")
    details = report["horizons"][str(horizon)]
    artifact = details["artifacts"][details["selected"]]
    path = (root / artifact["file"]).resolve()
    if path.parent != root or hashlib.sha256(path.read_bytes()).hexdigest() != artifact["sha256"]:
        raise ValueError("Model artifact checksum/path rejected")
    # joblib is trusted-local-only. Never accept uploaded model bytes or paths.
    bundle = joblib.load(path)
    latest = features(history)[-1]
    latest_time = datetime.fromisoformat(latest["timestamp"])
    if (datetime.now(timezone.utc) - latest_time).total_seconds() > 7 * 86400:
        raise ValueError("Inference history is older than seven calendar days")
    if latest_time > datetime.now(timezone.utc) or latest_time < datetime.fromisoformat(
        details["data_as_of"].replace("Z", "+00:00")
    ):
        raise ValueError("Inference timestamp is future or predates evaluated dataset")
    if latest["index"] != len(history) - 1:
        raise ValueError("Latest bar does not have complete features")
    values = np.asarray([latest["values"]])
    probabilities = bundle["model"].predict_proba(values)[0]
    explanation = {"status": "UNAVAILABLE", "notice": "SHAP unavailable for this runtime/model"}
    try:
        import shap

        base = bundle["base_model"]
        if details["selected"] == "logistic_regression":
            scaler, estimator = base.steps[0][1], base.steps[-1][1]
            shap_values = shap.LinearExplainer(estimator, scaler.transform(bundle["background"]))(
                scaler.transform(values)
            ).values
        else:
            shap_values = shap.TreeExplainer(base)(values).values
        array = np.asarray(shap_values)
        predicted_class = int(probabilities.argmax())
        if array.shape == (1, len(FEATURES), 3):
            contributions = array[0, :, predicted_class]
        elif array.shape == (3, 1, len(FEATURES)):
            contributions = array[predicted_class, 0, :]
        else:
            raise ValueError("Unsupported SHAP multiclass shape")
        explanation = {
            "status": "AVAILABLE",
            "class": LABELS[predicted_class],
            "contributions": [
                {"feature": name, "value": float(value)}
                for name, value in zip(FEATURES, contributions)
            ],
            "notice": "SHAP explains the uncalibrated base model output, not calibrated probabilities or causality",
        }
    except Exception:
        pass
    return {
        "status": "EVALUATED_MODEL",
        "horizon_sessions": horizon,
        "label": LABELS[int(probabilities.argmax())],
        "probabilities": dict(zip(LABELS, map(float, probabilities))),
        "features_as_of": latest["timestamp"],
        "model_created_at": report["created_at"],
        "dataset_sha256": report["dataset_sha256"],
        "held_out_metrics": details["metrics"][details["selected"]],
        "baselines": {
            name: details["metrics"][name] for name in ["majority_baseline", "momentum_baseline"]
        },
        "explanation": explanation,
        "notice": "Held-out historical evaluation is not a guarantee of future performance",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument(
        "--lightgbm", action="store_true", help="Include the optional local LightGBM candidate"
    )
    parser.add_argument(
        "--registry",
        action="store_true",
        help="Write beneath the canonical instrument hash for multi-instrument serving",
    )
    args = parser.parse_args()
    dataset = json.loads(args.dataset.read_text(encoding="utf-8"))
    output = (
        args.output / hashlib.sha256(str(dataset["instrument_id"]).encode()).hexdigest()[:24]
        if args.registry
        else args.output
    )
    report = train_dataset(dataset, output, include_lightgbm=args.lightgbm)
    print(
        json.dumps(
            {
                "manifest": str(output / "manifest.json"),
                "is_fixture": report["is_fixture"],
                "horizons": list(report["horizons"]),
            }
        )
    )


if __name__ == "__main__":
    main()
