# Known limitations

Private local research is the only approved data use. No paid feed, public redistribution, live streaming, current licensed corporate-event feed, complete exchange breadth or verified historical ML dataset is approved. Upstox live acceptance is blocked without credentials/use review. Phases3-11 remain pending. Existing portfolio missing-quote fallback, idempotency and auth risks remain recorded in FEATURE_AUDIT.md.

Phase 3 is now partially implemented: indicators and research error handling have
fixture-backed acceptance. Statements/shareholding/peer research remain pending.
Daily Upstox corporate-action adjustment is unverified; do not use it to claim
adjusted-return backtest or predictive performance. Session VWAP describes supplied
intraday bars only; it does not establish complete intraday coverage.
