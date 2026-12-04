# Implementation plan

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

## Current completion gate — 4 December 2026

Phases 0–11 internal implementation is complete for the approved private scope,
including the earlier phase 3–8 gaps. See ACCEPTANCE.md for all twelve journeys and
MANUAL_TESTING.md for the isolated launch/checklist. Historical checkpoints below
describe earlier work and do not override this status. External source/model/SMTP
acceptance remains explicit, not silently substituted with fixtures.

Phase 9 adds owned versioned strategy editing/import/export/reuse, saved original
requests, exact-session benchmarks and explicitly selected development simulations.
Phase 10 adds immutable owned stock/portfolio/risk reports, grounded saved-field
explanations, safe exports and applied research defaults. Phase 11 adds HttpOnly
cookie sessions/CSRF, source/error hardening, PostgreSQL concurrency/preservation,
browser/theme/responsive/accessibility checks and the manual acceptance workspace.
Earlier gaps now include published shareholding imports, scoped financial/sentiment
screens, four alert metrics, promotion policy, canonical holding confirmation,
observed account performance and preserved-history paper reset.

## Historical implementation notes

Follow phases in order. Do not advance past unresolved critical failures. Small reviewable commits; migrations are additive and reviewed. Preserve working data and services.

| Phase | Scope | Implementation | Gate |
| --- | --- | --- | --- |
| 0 | Repository audit | Inventory and baseline; no application changes | All five requested docs, matrix, UX defects, baseline and durable progress |
| 1 | UX foundation | Graphite tokens, responsive shell, task-oriented overview, accessible global search, shared states | Existing routes, theme persistence, keyboard search, responsive and regression checks |
| 2 | Market discovery | Provider provenance/cache, index/sector/breadth feeds, calendars, per-user watchlists + migrations | CRUD/isolation/search/cache and missing-data checks; licensed feeds explicit |
| 3 | Stock research | Shared financial metrics, statements, chart indicators and company/peer research | Indicators/period alignment/company lookup/provider failures verified |
| 4 | Evaluated predictions | Versioned datasets, time splits, 1/5/20-day LR/RF/XGBoost baselines, registry, calibration, SHAP | Leakage, serialization, out-of-sample evaluation and explanations verified |
| 5 | News intelligence | Licensed ingestion, FinBERT, entity mapping, deduplication/clustering, transparent score | Provenance/timestamps/determinism/missing inputs verified |
| 6 | Screener and alerts | Saved combined filters, multi-stock comparison, alert rules/evaluator/preferences/delivery | Filter logic, isolation, trigger deduplication and preference enforcement |
| 7 | Portfolio risk | Fix unavailable valuation, reconcile P&L, allocations and benchmark-aligned risk series | Independent risk formulas, missing data, accounting and isolation tests |
| 8 | Virtual trading | Idempotency, fees, pending/cancelled orders, cash reservation, equity snapshots | Conservation, concurrent requests, retry, cancellation and reset verified |
| 9 | Strategy lab | Extend existing no-code rules, saved strategies, benchmarks and exports | Temporal leakage, execution/costs, reproducibility and saved-result checks |
| 10 | Reports and personalization | Saved research, report/PDF/CSV exports, settings, preferences, assistant grounding | Export accuracy/permissions/preferences/email/auth regressions verified |
| 11 | System acceptance | All twelve supplied journeys and failure modes, desktop/tablet/mobile and themes | All required features verified or specific external blocker documented |

## Phase 1 change plan
Affected: root layout, shared Header/Sidebar/Footer, global tokens, StockSearch,
MarketIndicesBar, overview and reusable states; Playwright checks/config and CI.
No database migration or new backend endpoint. Risk: layout regressions on long
stock/portfolio/lab pages, API failure states, mobile overlays and auth visibility.
Use Superdesign canvas for visual source and Product Design audit for journey
priorities. Preserve routes and the existing assistant, trading and chart controls.

Later persistent features add models/schemas/services, a versioned migration,
authenticated endpoints, frontend integration and multi-user tests together.
Financial analytics get a pure independently tested module before UI presentation.
Data providers are introduced behind existing abstractions with explicit provenance.
Do not add inaccessible placeholder navigation for planned features.
