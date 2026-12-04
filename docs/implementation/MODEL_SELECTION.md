# Model selection

## Current offline policy and real sentiment evidence

Promotion policy is private-research-v2: prior held-out gates plus confirmed model
development rights, HTTPS rights evidence, and at least two evaluated purged
walk-forward folds for the selected candidate at every horizon. Manifest records
rights and expanding walk-forward evidence. Real datasets require these rights at
training time. FMP sources are rejected under the current personal-use AI policy.
Optional --lightgbm enables the installed boosting extra. All four candidates and
three horizons/folds executed on an explicit synthetic fixture; none promoted.
This is pipeline acceptance, not real predictive quality. Upstox/other adjusted
Indian histories and their model-development authorization remain unverified.

FinBERT is now actually installed/pinned/evaluated; FINBERT_EVALUATION.md contains
the300-human-label SEntFiN benchmark and limitations. The configured inference
adapter checks local provenance/weights and attaches retrospective benchmark
status. Source texts/weights/predictions remain ignored local artifacts.

## Promotion and inference gate — 4 December 2026

Serving now additionally requires promotion.json bound to the exact manifest SHA256.
After real authorized adjusted-data evaluation and review, an operator can run:

```powershell
python -m smartstock_ml.model_promotion PATH_TO_TRUSTED_REGISTRY --reviewer OWNER --evidence-url https://YOUR_REVIEW_RECORD --reviewed
```

Policy requires nonfixture explicitly adjusted data, purged1/5/20 horizons, at least
100 held-out observations each, three class supports >=15 that sum to test count,
finite metrics, balanced accuracy >=0.35 and both baselines, and log loss at least
0.01 better than the best baseline. This is an explicit minimum review gate, not a
financial-quality guarantee. Inference verifies promotion/manifest/artifact/runtime,
the same source/adjustment on every daily bar, chronological complete features and
history no older than7calendar days. Training rejects future or mixed-source bars.

No real registry was promoted or configured during this completion. Synthetic
training establishes pipeline behavior only. Real quality, FinBERT domain quality
and SHAP for a selected production runtime remain external acceptance.

## Historical implementation notes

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
