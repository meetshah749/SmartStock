# Completion acceptance — 4 December 2026

## Approved development database upgrade completed

The user explicitly approved the reviewed operation on 4 December 2026. No local app
or worker was running. A fresh online backup was created at
research-artifacts/backups/20261204T072623Z/pre-migration.sqlite and rehearsed again.
The additive schema was then applied to the actual existing local database. All
20 original application tables retain identical row hashes/counts; the resulting
schema has38 application tables. Integrity and schema equality passed before
adopting Alembic head f7c9b3642d66; final alembic check passed. No existing rows were
reset or deleted. SMTP remained disabled. The private approved-adoption-result.json
beside the fresh backup records the result. Earlier approval-pending/unmodified
source paragraphs below describe the state before this explicit approval/execution.

## Latest configured-provider checkpoint

Groq and Marketaux are configured and actually validated. FinBERT is downloaded,
checksum-pinned, locally configured and measured on300 published human-labelled
Indian headlines: balanced accuracy 0.753333, macro F1 0.754897, log loss 0.690745.
See PROVIDER_VALIDATION.md and FINBERT_EVALUATION.md for evidence and limits.
FMP authenticates for the US control, but all 72 Indian feature queries returned 402;
no Indian fundamentals/actions adapter was activated. Its personal terms prohibit
model development, independently of endpoint access. Authorized imports remain.
Upstox approval/token is pending; SMTP is intentionally deferred. No production
prediction artifact is activated. Local scheduler is prepared, not auto-installed.
Existing development DB remains untouched pending the specifically requested approval;
backup and clone rehearsal passed(MIGRATION_PLAN.md). Historical unconfigured/pending
descriptions below are earlier checkpoints, superseded by this paragraph.

All planned internal implementation batches through phases 9–11 and the recorded
phase 3–8 gaps are implemented. This is private local research acceptance with
explicit fixtures and honest unavailable states, not live-source certification.

| Journey | Implemented and checked | External acceptance |
| --- | --- | --- |
| Account/onboarding | Consents, recovery contracts, revoked sessions, HttpOnly proxy cookies, CSRF and account isolation | Real SMTP; public proxy/rate-limit deployment |
| Market discovery | Search, provenance, retry, canonical venue identity | Upstox live token; licensed complete breadth/calendar/events |
| Watchlists | Owned CRUD, persistence, sorting and browser integration | Live quote enrichment |
| Stock research | Shared indicators, owned published statements/shareholding, scope/period normalization, peers | Authorized source coverage and import accuracy |
| Predictions | LR/RF/XGBoost pipeline, purged evaluation, baselines, calibration, promotion gate, inference integrity | Real adjusted dataset, reviewed artifacts and real quality evidence |
| News/intelligence | Owned authorized imports, entity/dedupe/clusters, optional local FinBERT and explicit coverage | Permitted real feed, cached model and labelled evaluation corpus |
| Screener/compare | Saved combined filters, financial period/scope, sentiment freshness, bounded comparisons | Sourced universe breadth |
| Alerts | Four metrics, baseline/crossing dedupe, preferences/inbox, explicit worker and delivery support | SMTP delivery; operator-started worker |
| Portfolio | Exact accounting, observed performance, allocations, historical scenario formulas and exports | Adjusted histories for real risk; observations for actual returns |
| Paper trading | Fees, frozen fills, limits/reservations, concurrency, legacy identity confirmation, preserved-history reset | Live eligible source execution; no broker routing |
| Strategy Lab | Saved editable strategies, reuse, exact-session benchmark, complete JSON/CSV and bounded PDF | Actual adjusted source acceptance; fixtures separately opted into |
| Reports/settings | Owned immutable snapshots, source manifests, grounded explanations, exports and applied preferences | Imported source truth; optional general-purpose AI |

Automated evidence and exact final counts are recorded in TEST_STRATEGY.md. Manual
steps are in MANUAL_TESTING.md. Source statuses travel with reports and exports.
No production model, FinBERT weights, paid data feed, broker integration or SMTP
was silently activated. No existing user database was reset or migration-stamped.
