# Current feature matrix — 4 December 2026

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

Internal plan implementation is complete for private local research. Verified means
the automated scope in TEST_STRATEGY.md, not an assertion of live source/model/mail
quality. ACCEPTANCE.md maps all twelve journeys; KNOWN_LIMITATIONS.md records the
remaining external acceptance and operating boundaries.

| Feature | Current internal status | Remaining source/operating condition |
| --- | --- | --- |
| Quotes/search/indices | Implemented, provider/failure/browser checks | Configured live Upstox |
| Breadth/events/calendar | Provider contracts/unavailable UX implemented | Complete licensed coverage |
| Watchlists | Owned canonical CRUD/persistence verified | Live enrichment |
| Charts/indicators | Shared calculations/alignment/error handling verified | Actual provider coverage |
| Statements/shareholding/peers | Owned published imports, revisions, period/scope, research UI | Source rights/accuracy/coverage |
| Rule-based signals | Implemented and distinctly labelled | Suitable inputs |
| Evaluated predictions/SHAP | Offline pipeline, registry/promotion/inference safeguards tested | Real adjusted dataset/review/quality |
| News/sentiment/intelligence | Imports/dedupe/entities/optional classifier/coverage implemented | Permitted feed, local model, labelled evaluation |
| Screens/comparison | Saved combined financial/technical/sentiment filters, 2–6 comparisons | Bounded sourced universe |
| Alerts | Price/RSI/volume/change, dedupe/preferences/inbox/worker | SMTP; explicit worker; adjusted RSI history |
| Portfolio accounting | Exact paise/basis/charges/valuation failures verified | Eligible quotes |
| Performance/risk | Observations/flow adjustment, scenario formulas and missing-data guards | Recorded flow boundaries; adjusted history |
| Virtual trading | Idempotency, fees, limits/reservations, snapshots/reset/legacy identity | Educational simulation only |
| Strategy Lab | Owned versioned strategies, reuse, benchmarks and exports | Real source acceptance; explicit fixture option |
| Reports | Immutable owned snapshots, source manifests, grounded Q&A, exports | Source accuracy; bounded PDF summary |
| Auth/profile/onboarding/admin | Revocation/throttles/consents/HttpOnly sessions/CSRF checked | Real SMTP; public deployment controls |
| Assistant | Deterministic financial/report facts; optional general AI | Optional configured AI for general queries |
| Design/navigation | Responsive graphite shell, keyboard/theme/browser checks | Manual broad accessibility review |
| Preferences | Applied workspace/news/scope/horizon/theme/notification defaults | None for private local functionality |
