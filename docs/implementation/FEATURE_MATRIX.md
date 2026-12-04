# Feature matrix

Statuses: Working, Partially working, Broken, Demo only, Missing, Verified complete.
Existing status describes inspected functionality; final status requires executed acceptance.

| Feature | Existing status | Problems | Required changes | Priority | Tests | Final status |
| --- | --- | --- | --- | --- | --- | --- |
| Market quotes/search/indices | Partially working | Provider dependent; error/freshness UX | Provenance, retry, validated feed coverage | P1 | market_data/provider tests + browser | Partially working |
| Market breadth/sectors/global/events | Missing | No complete sourced feeds | Provider contracts/calendars + discovery views | P2 | feed/cache/non-trading-day checks | Missing |
| Watchlists | Missing | No model/API/page | Per-user CRUD, membership, sorting/filtering, migration | P1 | CRUD/isolation/browser | Missing |
| Research charts/indicators | Partially working | Core exists; research workspace incomplete | Preserve charts; extend controls, ATR/VWAP as valid | P1 | indicator/chart consistency | Partially working |
| Fundamentals/statements/shareholding | Missing | Metadata is not financial statements | Licensed periods, metrics, company research | P1 | period alignment/missing values | Missing |
| Rule-based signals | Working | Not a trained prediction or probability | Keep accurate labels; preserve availability errors | P1 | stock_analysis + ML tests | Working |
| Trained predictions/SHAP | Missing | No trained models/registry/calibration | Chronological evaluation, all horizons/models | P2 | leakage/inference/serialization/calibration | Missing |
| News/sentiment | Demo only | Demonstration fixtures | Licensed ingestion + FinBERT + provenance | P2 | ingest/dedupe/entities/timestamp/inference | Demo only |
| Intelligence score | Missing | No transparent composite score | Document weights/normalization/missing data | P2 | determinism/coverage | Missing |
| Stock comparison | Partially working | Two-stock technical and basic comparison | Shared metrics and multi-stock normalized views | P1 | comparison consistency | Partially working |
| Screener | Missing | No filters or saved screens | Combined filters, saved persistence | P2 | filter logic/isolation | Missing |
| Alerts/notifications | Missing | No persistent evaluator/delivery | Rules/preferences/deduplication/email support | P2 | trigger/delivery/preference checks | Missing |
| Portfolio holdings/P&L | Partially working | Silent purchase-price and wallet fallbacks | Truthful valuation and reconciliation | P0 | trading tests + independent P&L | Partially working |
| Portfolio risk/benchmarks | Missing | No risk time-series analytics | Allocation/correlation/beta/VaR/CVaR/ratios | P1 | formula/period/benchmark tests | Missing |
| Virtual trading/ledger | Partially working | Core exact accounting; no idempotency/fees/pending | Order lifecycle, reservations, fees, snapshots | P0 | cash/ledger/concurrency/idempotency | Partially working |
| Strategy builder/backtesting | Partially working | Existing custom rule engine and saved runs | Verify metrics/adjustments; benchmark/strategy saving | P1 | backtesting execution/leakage/cost tests | Partially working |
| Research reports/exports | Missing | No saved report pipeline | Stock/portfolio/risk PDF/CSV + reopen | P2 | accuracy/permissions/browser | Missing |
| Auth/profile/onboarding/admin | Partially working | Missing shared throttles and access revocation | Preserve existing flows; harden sessions/recovery | P0 | auth/security/admin/isolation | Partially working |
| Research assistant | Partially working | Optional LLM, no enforced fact grounding | Source context/citations/failure boundaries | P1 | assistant failure/data isolation | Partially working |
| Design system/navigation | Partially working | Blue gradients, dense flat nav, inaccessible search | Graphite shell, task hierarchy, responsive controls | P1 | browser/theme/keyboard/accessibility | Partially working |
| Personalization/settings | Partially working | Profile/theme only | Saved views/dashboard/news/notification preferences | P2 | persistence/isolation/browser | Partially working |

## Phase 1 verified progress
Shared application shell, overview, navigation, theme persistence, search keyboard
support, unavailable states and responsive layout are verified by the 28-test browser
suite. Specialized feature rows remain at their existing statuses until their full
phase acceptance is met. This does not mark predictions, news, risk or reports complete.
Onboarding failure/retry and real simulated buy/sell reconciliation are also verified.

Phase 2 follow-up: watchlist CRUD, canonical venue identity, duplicate handling,
ownership and SQLite migration round trip are implemented and tested. Chromium and
Firefox verify persistence and full CRUD through the actual Next proxy. Watchlists
are verified for this private fixture-backed scope; live quote enrichment is not
claimed. Discovery remains partial: eight-stock sample only, unsupported feeds
disclosed. Upstox fixtures do not establish live acceptance.

Phase 3 partial progress: SMA/EMA/RSI/MACD retained; Bollinger20/ATR14/session VWAP
added with explicit methodology, warmup nulls and timestamp alignment. The research
chart shows the metrics and unavailable daily VWAP. Independent calculation tests
and two-browser alignment/error/retry tests pass. Financial statements, shareholding
and peer research remain incomplete; do not mark the research phase complete.

Integrity follow-up: portfolio/wallet fabricated fallbacks are removed, including
auth/profile/admin responses. Missing valuation fails explicitly. User-scoped order
idempotency and atomic intent persistence are implemented; fee and pending/cancel
lifecycle work is still pending. Persisted auth limits and access-session revocation
are implemented; browser localStorage exposure and wider security acceptance remain.
These scoped fixes do not mark phases 7, 8 or 11 complete.

Strategy lab follow-up: selected Upstox daily history is now supported, with strict
source/interval/status checks and an explicit unverified-adjustment opt-in. Shared
ATR/Bollinger methodology and saved engine version align with research. Provider
contracts and two-browser opt-in/responsive checks pass; live acceptance, strategy
reuse/exports and full Phase 9 verification remain pending.

## Phase 3–7 coding batch (user-directed deferred verification)
- Research: persisted owned statement/source imports, publication-aware revisions,
  margins/YoY/period ROE, peer metadata and research UI now exist. Live statement/
  shareholding source coverage and comprehensive financial research acceptance remain.
- Predictions: LR/RF/XGBoost, purged chronological partitions, baselines, calibration,
  registry integrity and optional SHAP code are implemented. All candidates/horizons
  execute on labelled synthetic fixtures. No real model is activated or verified.
- News: authorized excerpt imports, URL deduplication, entity associations, normalized
  headline clusters, optional local FinBERT, evaluation utility and transparent score
  are implemented. No live news feed or real sentiment quality is established.
- Screener/comparison: bounded combined quote/technical filters, owned saved screens
  and 2–6 instrument comparison have APIs/UI. This is not exchange-wide coverage or
  a fully sourced fundamentals/sentiment screening universe.
- Alerts: canonical price-crossing rules, baseline suppression, atomic event dedupe,
  preferences, inbox, bounded delivery and explicit worker/API evaluation exist.
  No scheduler was installed; broader alert types and SMTP acceptance remain.
- Risk: cash-inclusive current-weight historical scenario, alignment, volatility,
  beta/correlation, Sharpe/Sortino, drawdown and historical VaR/CVaR now have API/UI.
  Adjusted history is required. Actual cash-flow-adjusted account performance is
  not implemented by this scenario, and live acceptance remains blocked.
Backend/ML/API/migration/build checks were deferred until code through Phase 7.
No Playwright was run in this batch; these new UI journeys are not browser-verified.

Follow-up browser acceptance (4 December 2026): 42/42 Chromium/Firefox checks pass,
including real-proxy workspace imports/fixture separation, saved screens/comparison,
alerts/preferences and empty risk. Screener/alerts/research fit three viewport sizes
in both themes; six mobile Chromium screenshots inspected. This supersedes the
earlier deferred-browser status for these journeys, not the source/model limitations.

Phase 8 implementation: existing market simulation now records exact configurable
charges and execution source/identity snapshots; separate owned limit intents reserve
cash/shares, evaluate explicitly, fill once and cancel without cash movement.
Portfolio controls expose schedules, reservation-aware spendable cash, pending and
terminal orders, recorded sources/charges and immutable equity observations. Wallet
and trade dialog disclose unreserved cash. Legacy holdings remain symbol-based;
true return accounting, public/live acceptance and PostgreSQL verification remain.
