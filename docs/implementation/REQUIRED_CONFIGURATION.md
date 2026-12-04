# External configuration needed

Keep secrets in backend/.env. Share provider names and coverage details in chat.

| Feature | Configuration or access needed | Work that can continue independently |
| --- | --- | --- |
| Upstox quotes and historical candles | UPSTOX_ACCESS_TOKEN generated for your own account | Adapter contracts, validation, caching, failure tests |
| Personal live streaming | Same token and UPSTOX_PERSONAL_USER_ID from authenticated /api/v1/auth/me | Protobuf decoding, subscriptions and reconnection tests |
| Historical model evaluation | Authorized historical OHLCV through Upstox, sufficient instruments and dates | Dataset preparation, temporal splitting, training/evaluation code and labelled fixtures |
| Fundamentals and corporate events | Confirm a structured provider subscription covering Indian statements, publication dates, earnings, actions and shareholding | Schema, ingestion adapter, research UI and unavailable states |
| Financial news and FinBERT evaluation | Provider access with Indian company coverage and permitted article processing, plus an appropriately labelled evaluation sample | Deduplication, entity mapping, inference and scoring code |
| Email verification and alerts | SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD and EMAILS_FROM_EMAIL | Templates, delivery retries and isolated tests |
| Optional research assistant | AI_API_KEY, AI_BASE_URL and AI_MODEL for an OpenAI-compatible provider | Source-grounded request construction and deterministic explanations |
| Public multi-user market display | Commercial exchange-authorized market-data agreement and provider credentials | Provider abstraction and account authorization |

Upstox personal access supports the approved private-development scope. Public distribution requires a separately authorized source.

Credentials are prerequisites for live acceptance. Fixture tests and rendering checks remain useful development evidence. Each phase report must record outstanding external acceptance.

Current implementation scope and test evidence are tracked in PROGRESS.md.

## Phase 3–7 local data/model configuration
- Statements/news: user-owned authorized imports are available in each stock's
  Sourced research panel. Explicit source URL, publication time, scope and rights
  confirmation are required. Fixture imports remain hidden by default. This does
  not activate a licensed provider or verify imported facts.
- Predictions: install optional `ml[research]`, prepare authorized adjusted daily
  history and train offline using the versioned JSON format in MODEL_SELECTION.md.
  Set PREDICTION_ARTIFACT_DIR to a trusted local registry. Fixture artifacts are
  rejected for serving. Joblib artifacts must never come from untrusted uploads.
- FinBERT: optional `ml[sentiment]`, a locally cached safetensors model directory,
  FINBERT_MODEL_PATH, FINBERT_REVISION and explicit private-use approval. The model
  card labels CC BY-NC-SA 4.0; production/public use is disabled by this adapter.
  A representative labelled corpus is still required for real sentiment acceptance.
- Alerts: persisted rules support explicit evaluation in /alerts. For unattended
  operation, configure an external scheduler for `python -m scripts.alert_worker
  --user-id YOUR_APPLICATION_UUID`; add --deliver-email only when intended. SMTP
  and a verified recipient are required. No scheduler is installed automatically.
- Risk: current-weight scenarios require explicitly adjusted daily histories for
  every holding and at least 30 shared consecutive-session returns. Upstox's
  unverified adjustment remains a blocker for this calculation; no raw-price or
  benchmark fixture substitution is used.
- Apply additive Alembic revision d5a7f1420b44 after its parents before deployment.
  No agent migration/reset has been run against the existing development database.

Phase 8 adds revision e6b8a2531c55 after d5a7f1420b44 for simulation schedules,
execution snapshots, limit intents and equity observations. Apply reviewed migrations
before deployment; the existing development database has not been migrated/reset.
Simulation charges are configured per account in Portfolio, default free. Limit
evaluation is manual from Portfolio; no scheduler or broker token is required for
fixture acceptance. Real fills require an eligible exchange-timestamped source.
