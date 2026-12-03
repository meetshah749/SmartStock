# Implementation plan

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
