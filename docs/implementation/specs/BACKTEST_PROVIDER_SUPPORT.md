# Provider-aware backtesting

Extend existing `_fetch_daily_history`, request schema and Lab form; keep the
existing engine, saved results and authenticated ownership. No new tables.
Support explicitly selected Yahoo and Upstox daily history. Preserve source and
adjustment metadata on saved results. Upstox end date is inclusive; Yahoo end date
is exclusive. Fetch warmup from the selected source, never substitute fixtures.
Reject mixed-source/nonhistorical/invalid-interval bars and unsupported providers.
Unverified corporate-action adjustment blocks by default; explicit request flag
`allow_unverified_adjustment` permits exploratory price-only simulations with a
visible caution. It is not verification of adjusted investment returns. Benchmark
uses the same opt-in and source. Bound Upstox ranges including warmup to adapter
limits. Resolve requested exchange before quote validation and reject suffix
conflicts. Tests use labelled provider payloads and preserve existing engine tests.
Missing credentials stay an external live-acceptance blocker.

Use the shared Wilder ATR/Bollinger implementations rather than a second rolling
ATR formula. Reject timezone-less bars and use Asia/Kolkata midnight boundaries
for Indian daily simulations. Expose engine methodology version in saved data so
previous results remain distinguishable after the indicator correction.
