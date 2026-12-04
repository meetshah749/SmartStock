# Known limitations

Private local research is the only approved data use. No paid feed, public redistribution, current licensed corporate-event feed, complete exchange breadth or verified historical ML dataset is activated. Upstox live acceptance is blocked without credentials. Phases 3–11 remain incomplete. FEATURE_AUDIT.md records historical findings; subsequent fixes are tracked below and in PROGRESS.md.

Phase 3 is now partially implemented: indicators and research error handling have
fixture-backed acceptance. Statements/shareholding/peer research remain pending.
Daily Upstox corporate-action adjustment is unverified; do not use it to claim
adjusted-return backtest or predictive performance. Session VWAP describes supplied
intraday bars only; it does not establish complete intraday coverage.

Integrity fixes remove purchase-price valuation, missing-wallet cash and automatic
re-credit fallbacks. API clients now receive explicit unavailable responses.
Order idempotency is optional for legacy API clients; clients must supply a stable
key to obtain replay protection. The first implementation covers filled market
simulation only, not pending/reserved/cancelled orders or configurable charges.
Shared auth limits use fixed windows and server-observed client addresses; the
current localhost proxy shares a bucket. Public deployment needs trusted proxy
attribution and PostgreSQL concurrency acceptance. Legacy access tokens require
refresh/login after session binding. LocalStorage XSS exposure remains.

Strategy lab now supports Upstox historical bars with explicit adjustment opt-in,
but live history acceptance still requires credentials. Shared Wilder ATR corrects
the previous rolling-average ATR; old saved runs retain their earlier methodology.
Saved strategy reuse/exports and full phase 9 acceptance remain incomplete.

Phase 3–7 batch now supplies import/storage/UI and offline analytics code, but does
not establish licensed feed coverage, active evaluated models, FinBERT quality or
browser acceptance. Models were trained/evaluated only on explicit synthetic fixtures
for pipeline verification. Real artifacts remain unconfigured; FinBERT weights and
appropriate labelled Indian news were not downloaded/verified. Risk describes a
constant-current-weight daily-rebalanced historical scenario, not actual account
performance. Sources require explicit adjustment; Upstox raw daily bars cannot fill
that gap. Screener bounds its catalog sample; source/sentiment/fundamental breadth
is incomplete. Alert evaluation needs explicit invocation or a configured external
worker; SMTP delivery is unverified and in-flight uncertain delivery is not retried
automatically. New UI has build/type evidence only because the user deferred
Playwright. Phases 8–11 and remaining internal gaps are still work.

Latest acceptance supersedes the earlier no-browser limitation: the user re-enabled
Playwright and the complete 42-test Chromium/Firefox suite passes, including sourced
workspace imports, screens, alerts and empty risk via the real proxy. New risk
metrics still lack live adjusted-source acceptance. No model/SMTP/PostgreSQL or
broader phase completeness claim follows from the browser fixtures.

Phase 8 now implements user-defined simulation charges, frozen execution records,
canonical IDs on new executions/intents, cash/share reservations, explicit limit
evaluation/cancellation and immutable equity observations. Legacy holdings and
orders retain symbol storage; a full canonical migration has not been performed.
No scheduler, market-hours queue, partial fills or broker routing exists. Charges
are user-defined educational assumptions, not Indian tax/broker fee accuracy.
Real quote execution now requires timestamps within 15 minutes; Yahoo's unknown
exchange timestamp remains unavailable for trading. Equity observations are not
cash-flow-adjusted actual performance. PostgreSQL concurrency/live acceptance remain.
