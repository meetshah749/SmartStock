# SmartStock implementation and readiness review

Reviewed 3 December 2026 against the source and the three supplied PDFs. This is
a source and automated-check review. The visual audit was skipped at the user's
request; responsive appearance and full accessibility have not been verified.

## Sources and interpretation

- **Report**: `B_Tech_Report_Format_Latex__3_ (2) (1).pdf`, 73 pages. Chapters
  5 and 6 describe the architecture and proposed implementation; chapter 6's
  phases are a roadmap, not proof that the features exist.
- **Presentation**: `Smart Stock AI_ Intelligent Stock Analysis System ppt.pdf`,
  7 pages. Pages 3-4 describe five core objectives; page 7 explicitly places
  validated ML, sentiment/risk improvements, OTP/security and payments in future phases.
- **Research**: `literature review, papers, motivation.pdf`, 5 pages. The
  literature synthesis and motivation call for integrated analysis, alerts,
  comparison, risk, backtesting and virtual portfolios. Paper descriptions were
  treated as supplied research context; their publication claims were not independently verified.

## Feature coverage

| Capability | Current evidence | Remaining work |
| --- | --- | --- |
| Stock discovery and market charts | Search, universe, quotes, OHLCV, indicators and chart components | Provider freshness monitoring, larger exchange coverage and chart drawing/customization |
| Technical analysis | RSI, MACD, moving averages and technical scores | Validate calculations against reference datasets and communicate daily/intraday frequency consistently |
| Multi-stock comparison | Two-stock technical comparison and basic quote comparison; route shadowing fixed | Multi-stock normalized charts, meaningful fundamentals comparison and saved comparison sets |
| AI research assistant | Configurable backend LLM endpoint; educational fallbacks | Source citations, document retrieval/embeddings, response evaluation and prompt/data isolation checks |
| Direction prediction | Technical rules using available history; no invented history fallback | Train Logistic Regression/Random Forest/XGBoost baselines, chronological validation, model registry, calibration, drift monitoring and SHAP explanations |
| News sentiment | Explicitly labelled demonstration fixtures | Licensed/source-linked ingestion, deduplication, event detection, timestamp handling and validated financial NLP |
| Company fundamentals | Provider company metadata and selected quote fields | Historical financial statements, ratios, earnings growth, shareholding and company announcements |
| Virtual trading | INR buy/sell, integer-paise balances, ledger and holdings; liquidation rounding fixed | Idempotent submissions, PostgreSQL concurrency/load tests, fees/slippage policy and advanced simulated order types |
| Portfolio tracking | Holdings, current value and realized/unrealized P&L | Persisted performance snapshots, allocation charts, correlation, diversification/health score, drawdown, stress tests, what-if and optimization |
| Backtesting | Date-bounded provider history, built-in strategies, trade/equity/drawdown output and stored runs | Benchmark comparison, walk-forward evaluation, corporate-action checks and portfolio strategies; no arbitrary Python execution service |
| Watchlists and alerts | No dedicated models/routes/pages found | Persistent per-user watchlists, price/indicator alert rules, evaluation jobs, delivery preferences and notification history |
| Onboarding and risk profile | Survey, stored profile and rule-based risk classification | Validated portfolio-level risk analytics; profile categories alone do not establish suitability |
| Authentication and recovery | JWT, refresh rotation, email verification/reset; SMTP delivery added | Shared rate limits, verification attempt limits, access-token revocation after reset, cookie/session security review and verified email delivery in staging |
| Mobile OTP | Profile phone fields only | SMS provider, challenge expiry, resend/attempt limits and verified-phone lifecycle |
| Payments | No payment integration | Billing model, gateway integration, verified webhooks, subscription entitlements and reconciliation (roadmap phase, not core virtual trading) |
| Background infrastructure | Provider integrations and REST/WebSocket endpoints | Persistent ingestion jobs, shared caching, reliable event delivery, workers and operational monitoring |

## Fixes in this branch

1. Removed container configuration, the unrelated backend npm lockfile and the
   tracked local database backup. Database backups remain on disk but are ignored.
2. Centralized every frontend API origin and trimmed trailing slashes, so remote
   deployments no longer silently call the visitor's localhost.
3. Restored the comparison endpoint by registering its static route before the
   generic stock-details route.
4. Serialized virtual orders through a database wallet write lock, preserved exact
   remaining cost basis and rejected invalid/non-INR execution quotes. Empty
   wallets no longer show a fallback balance in the trade modal.
5. Replaced predictable recovery tokens/codes, restricted development credential
   exposure, invalidated previous recovery challenges and revoked refresh tokens
   after password reset. Added password byte-length/name validation and production
   secret/debug configuration checks.
6. Implemented actual SMTP verification/reset delivery with TLS and truthful
   delivery status. SMTP is credential-dependent and has not been tested against
   a live mail server.
7. Removed synthetic prediction/comparison history. Insufficient history now gives
   a clear unavailable response; technical-rule and demo-news limitations are visible.
8. Fixed RSI to use the latest window, including a neutral value for flat prices.
9. Replaced swallowed schema-alter errors with column inspection and added an
   executable Alembic schema revision; the previous initial revision was empty.
10. Made navigation available on small screens, added current-page indicators,
    account-menu dismissal, keyboard focus, a skip link and reduced-motion support.
11. Standardized API module placement and made test settings deterministic before
    provider initialization. Added regression tests and automated CI checks.
12. Upgraded Next.js from 14.2.35 to 16.5.0 and refreshed vulnerable transitive
    packages. The final npm audit reports zero vulnerabilities. Migrated linting
    to ESLint's flat configuration; React 18 is retained and supported but
    deprecated by Next.js 16, so a React 19 migration remains follow-up work.

## Release gates

**Before a public pilot:** add shared login/recovery/verification throttling,
review browser token storage and access-token invalidation, verify SMTP delivery,
exercise wallet races and retry/idempotency handling on PostgreSQL, add deployment
secrets/HTTPS management, and perform a browser-based responsive/accessibility audit.
Keep demo data visibly labelled; do not present rule strengths as probabilities.

**Before claiming the report's AI capabilities:** establish versioned datasets,
time-aware splits and baselines; report out-of-sample precision/recall/F1,
calibration and strategy costs. Add model artifacts, data lineage and monitoring.
There is no evidence in this repository for trained ML accuracy claims.

**Before operating at scale:** validate PostgreSQL migrations and rollback,
backup/restore drills, retention rules, provider failure handling, observability,
load limits and dependency vulnerability remediation. Current automated checks
do not prove production readiness.

## Migration procedure

For a **new empty database**, run `python -m alembic upgrade head` from `backend/`
before starting the application. The new revision creates the application schema.

For an **existing database created by application startup**, back it up, compare
its tables/columns/indexes with the model metadata, and reconcile differences first.
Only after confirming equivalence, run `python -m alembic stamp head` to establish
the baseline. Do not run the create-table revision against existing application
tables and do not blindly stamp a database with schema drift.

The compatibility initializer remains for local legacy databases. It is not a
replacement for reviewed, versioned production migrations.

## Validation limits

Backend regression tests pass (see the PR for the current count). Frontend type checking and the production build pass;
all application routes appear in the build. ESLint reports zero errors and 17
React effect/dependency warnings. SQLite migration upgrade/downgrade/check and
repeatable schema initialization also pass. No live SMTP, paid data feed,
PostgreSQL load test, deployment, payment integration or browser visual audit was
performed. Consult the PR for the final check counts and remaining blockers.
