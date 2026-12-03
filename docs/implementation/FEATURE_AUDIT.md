# Feature audit - Phase 0

Scope: source inspection of frontend routes/components, backend routes/services/models,
ML package, migration history and CI; 62 backend + 2 ML baseline tests. Existing
project-review.md is context, not evidence that a phase is complete. This audit makes
no production-readiness claim. See FEATURE_MATRIX.md for coverage and next work.

## Current journeys and source findings
A - Research: directory/search - quote/chart - technical rules - comparison works in
parts. Fundamental statements, shareholding, reliable news, trained predictions and
watchlists are absent. Provider failure must remain visible, not become fabricated data.
B - Portfolio: authenticated buy/sell, wallet ledger, holdings and P&L exist. Services
silently use average purchase prices when quotes are missing and invent a ₹500
balance when no wallet exists. These are financial correctness defects for Phase 7.
C - Strategy: built-in and custom condition schemas, costs/slippage, next-open
execution, saved runs and result views exist. Do not rebuild these as missing;
audit benchmark alignment, annualization, adjusted prices and saved strategy reuse.

## API inventory
All routes mount under /api/v1. stocks: status/search/indices/universe/list,
compare/basic, symbol detail/quote/prices/indicators, WebSocket. stock_analysis:
symbol prediction/news, stocks/compare and news. auth: register/login/me/refresh/
logout/verify-email/resend-verification/forgot-password/reset-password. users:
me and profile GET/PUT. onboarding GET/POST. portfolio summary/holdings. wallet
balance/ledger. orders buy/sell/list. backtesting strategies/run/analyze/runs/detail.
assistant chat. admin analytics/users/toggle-active/toggle-admin/adjust-wallet/orders.
health GET. No watchlist, screener, alert, report or model-training API exists.

## Highest priority defects and risks
1. Missing quotes become purchase-price valuations, concealing unavailable P&L.
2. Approximate recurring holiday dates can misstate exchange trading status.
3. Orders lack persisted idempotency keys; retried requests can execute twice.
4. LocalStorage token exposure; password reset does not revoke access JWTs;
   no shared authentication throttle or verification attempt budget.
5. MarketIndicesBar shows a perpetual loading state after empty/failed responses.
6. StockSearch permits stale response races and lacks keyboard result selection,
   an accessible label, clear-button name and distinguishable provider errors.
7. Homepage prioritizes milestones, internal accounting and promotional cards over
   the three research/portfolio/strategy tasks.
8. Footer contains nonfunctional policy controls, unsupported production-ready and
   probabilistic-model claims. Sample news is labelled, but is not an actual feed.
9. No frontend browser suite; 17 existing lint warnings; no complete visual or
   authenticated journey acceptance. Public provider and SMTP operation unverified.

## Screenshot-based UX findings
1. Overview (01-overview.png): search and three functional next-step links exist.
   Oversized gradient panel, implementation milestone badge and redundant feature
   cards consume the first viewport. Indices remain loading, news absence has no
   provider error. Footer policy spans appear clickable but have no destinations.
2. Directory (02-stocks.png): search and exchange filters are visible. Large centered
   intro pushes content down. Zero equities and no error affordance are ambiguous
   during unavailable API data. This does not prove the directory is empty normally.
3. Portfolio entry (03-portfolio.png): login guard is functional. Login explains the
   task, with password recovery and registration links. It promises watchlists that
   do not exist. Authenticated holdings/allocation not visually audited.
4. Lab entry (04-backtesting.png): logged-out redirect to login; strategy interaction
   requires an isolated authenticated browser session and remains unverified.
Screenshots cannot establish keyboard support, contrast compliance, calculation
accuracy or end-to-end authenticated behavior. Preserve these evidence limits.

## External requirements
Licensed company statements/shareholding/events, reliable financial news rights,
NSE/BSE holiday source, evaluated historical ML datasets and model artifacts,
SMTP staging credentials, isolated PostgreSQL, optional TrueData/LLM configuration.
An unimplemented internal feature is pending work, not an external blocker.

## Additional Phase 1 findings
Responsive screenshot review exposed hardcoded RSI 54.20, MACD BULLISH (+1.45),
and universal 15-minute delay labels in the stock UI. Those frontend fallbacks are
removed; missing metrics/history now show unavailable and chart status comes from
the quote. The frontend portfolio net-worth calculation also substituted ₹500 for
a legitimate zero cash balance; it now uses actual summary values and hides the
metrics when portfolio retrieval fails. The backend missing-quote valuation and
missing-wallet behavior remain Phase 7 work and must not be described as fixed.
Comparison's confidence label was an uncalibrated heuristic; the UI now identifies
it as heuristic strength. The backend response field remains for compatibility.
