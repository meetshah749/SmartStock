# Phases 3–7 implementation continuation

User directs coding through Phase 7 before the next broad test run and no Playwright
until after Phase 7. Preserve data and existing routes. Deferred verification is not
acceptance. No credentials or real model performance may be fabricated.

## Phase 3 — sourced research
Persist immutable user-owned statement snapshots referencing canonical Instrument
UUIDs, period/publication metadata and source URLs. Authenticated private imports
require explicit rights confirmation. Reuse the decimal fundamentals normalizer;
read views filter publication cutoff/revisions and scope. Research UI shows statement
periods, actual ratios and unavailable states; peer lookup uses curated sector metadata.

## Phase 4 — offline evaluated prediction pipeline
Extend smartstock_ml with causal price/volume features and 1/5/20-session ternary
labels (±1% threshold explicit). Chronological train/calibration/test partitions purge
overlapping forward horizons. Training-only standardization, Logistic Regression,
Random Forest and XGBoost compare with majority/momentum baselines on held-out data;
report balanced accuracy, macro F1, log loss and multiclass Brier, not invented confidence.
Optional research dependencies, no automatic download. JSON metadata + trusted local
joblib artifacts and SHA256 manifest. SHAP for supported tree/linear models, explicitly
unavailable on failure. Inference rejects wrong source/adjustment/schema/stale artifacts.
Fixture datasets may exercise code but may never activate a model as live/evaluated
market evidence. No network training in request handlers.

## Phase 5 — news intelligence
Persist user-owned authorized headline/excerpt imports with canonical instrument
IDs, URLs, provider, timezone-aware publication/retrieval, hashes and cluster keys.
No full-article mirroring. Deduplicate canonical URLs/content, cluster near-identical
headlines. Optional locally cached pinned ProsusAI/finbert inference; no fabricated
sentiment if missing. Transparent score uses technical and recent sentiment components,
explicit weights, coverage and timestamps; missing inputs remain unavailable.

## Phase 6 — screener, comparison, alerts
Bounded curated-universe quote/indicator screener, combined finite filters, disclosed
coverage; saved user-owned filter definitions. Multi-stock comparison reuses same
metrics. Persistent price alerts use canonical instruments, edge-trigger semantics,
initial-baseline suppression, deduplicated notification events and user preferences.
Explicit authenticated evaluation/worker command; no claim of unattended scheduling
without a configured worker. Email delivery respects preferences, retries and records
status; missing SMTP is unavailable, not delivered. APIs enforce ownership.

## Phase 7 — portfolio risk
Reuse exact accounting/provenance fixes. Add aligned adjusted-history risk on current
holdings, explicitly a static current-weight historical scenario, not actual
cash-flow-adjusted portfolio performance. Daily volatility, drawdown, beta/correlation,
Sharpe/Sortino (0% risk-free), historical VaR/CVaR 95% and allocations with explicit
252-session annualization. Complete-case date alignment, no forward fills or invented
quotes; minimum 30 returns, adjusted-price requirement, benchmark coverage disclosed.
Expose analytics API/UI with loading/error/empty states. After coding through Phase 7,
run financial/unit/API/migration/build checks together; defer Playwright until then.

Persistent additions use additive migrations only, exercised on disposable SQLite
at the deferred gate. Existing development database is never reset or auto-migrated.
