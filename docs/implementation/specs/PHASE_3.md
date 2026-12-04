# Phase 3 research technical specification

Extend `smartstock_ml.technical_indicators` and the existing stocks indicators API;
preserve chart and signal clients. Add 20-bar Bollinger bands (population standard
deviation, multiplier 2), Wilder ATR14 (first true range high-low, seed mean of first
14 ranges), and session VWAP using typical price and volume. VWAP is applicable only
to intraday timestamped bars, resetting on Asia/Kolkata session dates; daily bars
must return null with an explicit reason. Zero cumulative volume stays unavailable.
Reject invalid periods; missing OHLCV must never become invented prices or volumes.
Keep chronological input order and return aligned warmup nulls. Existing RSI/MACD
latest fields must be null/unavailable until enough observations exist. Flat RSI
with zero gains and losses is 50, with only gains 100 and only losses 0.

No schema migration. Tests use independently hand-computed examples, warmup,
session resets, zero volume and future-extension invariance. Extend the existing
research summary with ATR/Bollinger/VWAP and methodology labels only after engine
verification. Fundamentals/statements need separate provider-neutral period and
publication-time contracts before UI; external statements coverage remains blocked.
Phase 3 cannot be declared complete from indicators alone.

Research request lifecycle: abort requests on symbol/attempt changes; discard late
responses, clear old indicators, bound timeouts and expose retry. Valid quotes may
lack a previous close; render session-change unavailable instead of calling numeric
formatters on null. Chart summaries must match the latest price-bar timestamp.

Fundamentals normalization (independent of source activation): add a pure
`smartstock_ml.fundamentals` module accepting explicit statement type, canonical
instrument ID, period start/end, publication timestamp, currency, scale, scope
(consolidated/standalone), provider and source URL. Decimal values only, missing
fields remain null, zero/negative ratio denominators are unavailable. Do not mix
statement scopes, currencies, period durations or versions in growth calculations.
YoY growth compares matching annual/quarter periods approximately one calendar year
apart and requires a strictly positive baseline. ROE requires average beginning/end
equity; no ending-equity shortcut. Historical views exclude unpublished records.
This is source-normalization infrastructure, not an active statements feed/API.
