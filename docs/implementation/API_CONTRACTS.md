# API contracts

## Configured private research extension

POST /research/{symbol}/sync-news?exchange=NSE|BSE requires the active owner and an
exact canonical instrument. Returns status/imported/duplicates/rejected; at most
three provider excerpts, exact entity/country/venue, publication within30-days.
Owned article/source/fixture rules and normal authenticated retrieval remain.
UNCONFIGURED, RATE_LIMITED, LOCAL_DAILY_BUDGET_EXHAUSTED and provider failure are
explicit results. One-hour cache and separate atomic25-request/day local budget.
Report/backtest Groq output is validated source-ID selection only: the server
renders measured values. Invalid/limited/unavailable AI leaves a deterministic
explanation with ai_status. FinBERT responses carry matching actual retrospective
benchmark evidence and explicitly limited headline-level interpretation.

## Completion contracts — 4 December 2026

All following routes are under /api/v1, require the active owner, and never expose
another user's documents. Historical contracts below remain unless superseded here.

- GET/PUT /documents/preferences: home_view overview/watchlists/portfolio, news_sort
  newest/oldest, statement_scope consolidated/standalone, default_horizon 1/5/20.
- POST/GET /documents/strategies; PUT /documents/strategies/{id}: validated strategy,
  costs/position size/name. PUT requires the current version; stale writes return409.
- POST/GET /documents/reports: kind stock/portfolio/risk, name, optional instrument
  and user notes; snapshot values come from server services, never client metrics.
- GET/DELETE /documents/{strategy|report}/{id}; GET .../{id}/export?format=json|csv|pdf.
  Missing/non-owned IDs return404; reset archive reports cannot be deleted.
- POST /documents/reports/{id}/explain with question: deterministic saved-field answer.
- POST /documents/shareholding: canonical symbol/exchange, period_end, timezone-aware
  published_at, HTTPS source_url, provider/version, disjoint finite category percent
  values, rights_confirmed and explicit is_fixture. Future sources are rejected.
- GET /documents/news[?ticker=...]: owned, non-fixture authorized imports in saved order.
- GET /portfolio/performance: actual saved observations; null TWR if flow boundaries
  are missing. POST /portfolio/holdings/{id}/identity explicitly confirms NSE/BSE.
- POST /portfolio/reset: confirmation RESET VIRTUAL ACCOUNT and stable client_key;
  idempotent permanent archive/receipt, active balance INR500, preserved histories.
- GET /backtesting/runs/{id}/export?format=json|csv|pdf; saved results now include the
  original request/schema2. allow_development_data defaults false and only enables
  the explicitly selected private nonproduction fixture provider.
- Alert metric price/rsi14/volume/change_percent; threshold remains a Decimal in
  natural metric units in API. Existing alerts default price after migration.
- Screener min_revenue/min_profit_margin/min_roe/min_sentiment plus financial_period
  annual/quarterly and financial_scope consolidated/standalone. Absent data never
  matches bounds. Comparison includes matching published financial metrics.
- GET /users/me/consents returns actual records/unknown, not assumed acceptance.
- Legacy news endpoints return [] by default; explicit demo=true is labelled synthetic.

Browser register/login/refresh return user/session status without JWTs; HttpOnly
cookies carry the proxy session. Direct backend API bearer contracts are unchanged.
Mutations with a foreign browser Origin return403 at the Next proxy.

## Historical implementation notes

Phase2 is specified in specs/PHASE_2.md. Existing stock endpoints retain legacy fields with added explicit provenance; detailed implemented contracts and verification results will be added with code. New persistent IDs are UUIDs associated with exchange and instrument identity. Authentication and ownership must be checked server-side.

Implemented Phase 2 routes (all under `/api/v1`):
- `GET /market/overview`: eight-stock sample, observed/expected counts, sample
  breadth, equal-weight sector proxies, source/status and unavailable capabilities.
- `GET /market/provider`: selected source, capabilities, configuration reason and
  explicit public-distribution approval flag (false).
- `/watchlists`: authenticated GET (limit/offset), POST (name, 201).
- `/watchlists/{id}`: authenticated GET, PATCH (name), DELETE (204).
- `/watchlists/{id}/items`: POST (symbol, exchange NSE/BSE); duplicate membership
  returns the existing list. Conflicting suffix/venue returns 422.
- `/watchlists/{id}/items/{member_id}`: DELETE (204). Another user's list/member
  returns 404. Names are trimmed, length bounded and unique per user (409).
- `WS /market/stream`: first-message application token, configured personal-owner
  check; subscribe/unsubscribe with canonical `instrument_keys`. At most 100 keys
  per browser; shared reference-counted upstream capped at 500 instruments.

Browser acceptance uses the real fixed-upstream Next proxy, including bearer
headers, POST/PATCH/DELETE and empty 204 responses. Fixtures establish no live rights.

Research indicators: `GET /stocks/{symbol}/indicators?timeframe=...` preserves
existing arrays and adds `bollinger20` (upper/middle/lower), `atr14`, `session_vwap`,
methodology and latest summaries. Warmup/missing values are null, status UNAVAILABLE.
Top-level timestamps align arrays to price bars, with source/status/adjustment metadata.
Daily or unspecified bar intervals never qualify for session VWAP. Invalid closes
return safe 503 rather than non-finite JSON or invented values.

Financial integrity: buy/sell accept optional printable non-whitespace ASCII
`Idempotency-Key` (1–100 chars), unique per user. Identical completed requests
replay the same 201 order; changed side/symbol/quantity returns 409. Key and fill
commit atomically; failed fills leave the key reusable. Legacy requests without
keys remain supported. Apply the additive order-intent migration before deployment.
Order timestamps normalize to UTC, including SQLite reloads.

Wallet/valuation absence returns safe 503, never invented cash or purchase-price
valuation. Holding responses add source/data_status/quote_timestamp; summary adds
valuation_status. Auth access JWT sid references an owned active persisted refresh
session; logout/reset/rotation revoke corresponding access. Old access tokens need
refresh/re-login. Auth limit failures return 429/Retry-After; see integrity spec for
quotas and current fixed-window/private-proxy assumptions.

Backtest requests add `allow_unverified_adjustment` (false by default). The selected
Yahoo/Upstox daily source must disclose history/interval/adjustment provenance.
Unknown adjustment returns 422 unless explicitly opted in; saved `data` includes
actual provider/source, price_adjustment, opt-in flag and shared engine_version.
No provider fallback is used. Upstox ranges include warmup and respect its adapter
limit. Exchange/suffix mismatch is 422. Existing runs remain readable unchanged.

## Phase 3–7 batch
All user-owned routes require active authentication; IDs are scoped to the user.
- POST /research/statements: instrument symbol/exchange, kind (income/balance_sheet/
  cash_flow), annual/quarterly period, publication time, currency/scale/scope,
  provider/source_url/version/values and rights_confirmed. Private use only;
  immutable digest deduplication, maximum 500 snapshots per instrument/account.
- GET /research/{symbol}/statements: exchange, scope, as_of and include_fixtures.
  Publication-aware revision selection, decimal amounts, margins, comparable YoY
  and period return on average equity when both balance-sheet endpoints exist.
- POST /research/articles: authorized title/excerpt/source/HTTPS URL/publication,
  instrument associations, fixture classification. No full article mirroring.
- GET /research/{symbol}/news and /intelligence: owned source records and descriptive
  score with explicit coverage; fixture records never enter the sourced score.
- GET /research/{symbol}/prediction?horizon=1|5|20: eligible trusted artifact output
  or explicit UNAVAILABLE, separate from legacy rule-based signals.
- GET /research/{symbol}/peers: bounded curated sector peers (public metadata).
- POST /workspace/screener: combined quote/technical filters; returns bounded
  coverage, source/status and missing-metric behavior. GET /workspace/compare
  accepts 2–6 comma-separated symbols and returns common, currency-labelled metrics.
- GET/POST /workspace/screens, DELETE /workspace/screens/{id}: owned filter saves.
- GET/POST /workspace/alerts, DELETE /workspace/alerts/{id}: canonical-instrument
  price crossing rules. POST /workspace/alerts/evaluate establishes baseline before
  crossing events, requires fresh timestamped quotes and deduplicates atomically.
- GET/PUT /workspace/preferences: in-app/email flags. GET /workspace/notifications,
  PATCH /workspace/notifications/{id}/seen, POST /workspace/notifications/deliver:
  owned notifications, bounded verified-email delivery and recorded unavailable/
  failure states. Evaluation and delivery require explicit invocation or a worker.
- GET /portfolio/risk: at most 20 current holdings, cash-inclusive weights and
  adjusted-history constant-weight scenario. Empty/insufficient/unknown-adjustment
  states contain no invented risk estimates. Actual cash-flow-adjusted returns
  are not claimed. Methodology and date/benchmark coverage accompany metrics.

## Phase 8 simulation accounting
- GET/PUT `/orders/fees`: owned simulation schedule, integer flat_paise and basis_points,
  monotonically increasing version. Default version 0 is free simulation. No actual
  broker/statutory charges are inferred. Pending orders retain their frozen schedule.
- Filled order responses add fee_paise, signed cash_delta_paise, canonical instrument_id,
  frozen fee_schedule and provenance. Original notional total_amount_paise retains
  its meaning. Legacy orders have null snapshots; their history is not rewritten.
- GET/POST `/orders/limits`: newest 100 owned intents; create with symbol, exchange,
  side BUY/SELL, integer quantity/limit_price_paise and printable client_key. Identical
  user/key replay returns the same intent; changed intent is 409. Maximum 50 pending.
- POST `/orders/limits/{id}/evaluate`: explicit single evaluation. PENDING remains
  reserved when the observed price does not cross. Successful execution atomically
  links one filled Order; terminal replays create no new execution. No partial fills
  or unattended scheduling. Quote failure returns an error and preserves the intent.
- POST `/orders/limits/{id}/cancel`: owned, idempotent cancellation of pending intents;
  filled intents return 409. Another user's ID returns 404 on either action.
- Wallet balance adds reserved_paise and available_paise. Reservations do not debit
  the ledger; market orders and admin adjustments respect the same wallet lock.
- GET/POST `/portfolio/snapshots`: newest 100 owned immutable equity observations,
  maximum 1000 stored. Exact cash, reserved cash, positions, cost basis, equity and
  realized P&L include source/status/timestamps. Failed valuation persists nothing.
- Real executions/observations need sourced INR quotes, a valid NSE/BSE identity
  and exchange timestamp within 15 minutes (maximum 60-second future tolerance).
  Explicit benchmark fixtures are permitted only outside production and remain
  DEVELOPMENT DATA. Unknown Yahoo timestamps cannot qualify as execution quotes.
