import pytest

from smartstock_ml.sentiment_evaluation import evaluate


def test_explicit_fixture_sentiment_evaluation_and_invalid_probability_rejection():
    records = [{"text": label, "label": label} for label in ["positive", "negative", "neutral"]]

    def predict(text):
        return {
            label: 0.8 if label == text else 0.1 for label in ["positive", "negative", "neutral"]
        }

    result = evaluate(
        records,
        predict,
        dataset_version="explicit-fixture-v1",
        is_fixture=True,
        model_revision="synthetic-predictor",
    )
    assert result["balanced_accuracy"] == 1
    assert result["macro_f1"] == 1
    assert result["is_fixture"] is True
    with pytest.raises(ValueError):
        evaluate(
            records,
            lambda text: {"positive": 1},
            dataset_version="fixture",
            is_fixture=True,
            model_revision="fixture",
        )
