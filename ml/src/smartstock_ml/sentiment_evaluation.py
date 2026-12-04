"""Evaluate a frozen sentiment candidate on an explicitly labelled held-out corpus."""

import math

LABELS = ("negative", "neutral", "positive")


def evaluate(records, predict, *, dataset_version, is_fixture, model_revision):
    if (
        not dataset_version
        or not model_revision
        or not isinstance(is_fixture, bool)
        or len(records) < 3
    ):
        raise ValueError("Versioned corpus, fixture classification and model revision are required")
    matrix = {label: {other: 0 for other in LABELS} for label in LABELS}
    losses = []
    for row in records:
        if (
            row.get("label") not in LABELS
            or not isinstance(row.get("text"), str)
            or not row["text"].strip()
        ):
            raise ValueError(
                "Each record needs text and a negative/neutral/positive reference label"
            )
        probabilities = predict(row["text"])
        if (
            set(probabilities) != set(LABELS)
            or any(
                not math.isfinite(value) or not 0 <= value <= 1 for value in probabilities.values()
            )
            or abs(sum(probabilities.values()) - 1) > 1e-5
        ):
            raise ValueError("Predictor must return normalized finite probabilities for all labels")
        label = max(probabilities, key=probabilities.get)
        matrix[row["label"]][label] += 1
        losses.append(-math.log(max(1e-15, probabilities[row["label"]])))
    recalls, f1s = [], []
    for label in LABELS:
        actual = sum(matrix[label].values())
        if actual == 0:
            raise ValueError("Evaluation corpus must contain every sentiment class")
        predicted = sum(matrix[other][label] for other in LABELS)
        recall = matrix[label][label] / actual
        precision = matrix[label][label] / predicted if predicted else 0
        recalls.append(recall)
        f1s.append(2 * precision * recall / (precision + recall) if precision + recall else 0)
    return {
        "model": "ProsusAI/finbert",
        "model_revision": model_revision,
        "dataset_version": dataset_version,
        "is_fixture": is_fixture,
        "observations": len(records),
        "confusion_matrix": matrix,
        "balanced_accuracy": sum(recalls) / 3,
        "macro_f1": sum(f1s) / 3,
        "log_loss": sum(losses) / len(losses),
        "notice": "Fixture metrics do not verify financial-news sentiment quality. Real acceptance requires a representative held-out labelled corpus and verified artifact provenance.",
    }
