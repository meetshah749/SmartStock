# Model selection

No trained model selected. Phase4 pending: chronological 1/5/20-session LR, RF, XGBoost versus majority/momentum, purged gaps, training-only preprocessing, held-out calibration/evaluation, versioned artifacts and SHAP. Existing technical rules are not probabilities.

## Implemented offline pipeline (4 December 2026)
`smartstock_ml.predictions` now prepares causal daily return/RSI/SMA/ATR/volume/
volatility features and ±1% Down/Neutral/Up labels at 1/5/20 observed sessions.
60/20/20 chronological training/calibration/test partitions purge forward-label
overlap. StandardScaler is training-only for Logistic Regression; RF and XGBoost
are compared with majority and five-session momentum baselines. Frozen-estimator
sigmoid calibration uses calibration rows only. Selection uses calibration log loss;
held-out scores are reporting only. Metadata records macro F1, balanced accuracy,
log loss, multiclass Brier, source, schema, dataset hash and library versions.

Trusted local joblib files have SHA256 manifest checks. Fixture artifacts cannot
serve predictions. Inference requires matching instrument/source/adjustment, runtime
versions, eligible timestamps and model age. Optional SHAP explains base-model
outputs and explicitly does not explain calibrated probabilities or causality.
There is no activated market model and no verified Indian-market performance.

Install optional offline research dependencies with `pip install -e "../ml[research]"`
from backend. Run `python -m smartstock_ml.predictions dataset.json artifacts --registry`.
Dataset JSON must include source, adjustment_status=PROVIDER_AUTO_ADJUSTED,
instrument_id (stable provider key), is_fixture (boolean), and chronological daily
history with OHLCV, source and bar_interval=1d. Set PREDICTION_ARTIFACT_DIR to the
registry only after reviewing non-fixture held-out evidence. Never load untrusted
joblib files. No model downloads or training run inside HTTP requests.

## Sentiment candidate
The [ProsusAI/finbert model card](https://huggingface.co/ProsusAI/finbert), checked
4 December 2026, labels its license **CC BY-NC-SA 4.0**. It is not enabled for public/
production use. Local cached safetensors inference requires explicit private-use
configuration and a declared revision. No automatic download occurs. Output is
labelled MODEL_INFERENCE_UNEVALUATED until suitable evaluation exists. The pure
`sentiment_evaluation` utility reports class-balanced metrics on explicitly labelled
held-out corpora; synthetic metrics cannot establish news quality.

Primary implementation references: [sklearn calibration](https://scikit-learn.org/stable/modules/calibration.html),
[XGBoost Python API](https://xgboost.readthedocs.io/en/stable/python/python_api.html),
[SHAP TreeExplainer](https://shap.readthedocs.io/en/latest/generated/shap.TreeExplainer.html).
