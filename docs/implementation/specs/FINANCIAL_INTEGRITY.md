# Financial integrity priority fixes

Prioritize existing P0 defects before expanding unfinished features. Reuse portfolio,
wallet and order services. Preserve integer-paise storage and existing client shapes.

Portfolio/wallet: missing wallet returns safe 503, never an invented initial balance.
Missing, invalid, non-INR or explicitly unavailable/stale quotes return safe 503 for
valuation; do not substitute purchase cost or present partial totals as complete.
Keep existing frontend failure/retry states. Valuation rounds quotes to paise using
Decimal HALF_UP, then multiplies integer quantity; sum exact paise before conversion.
Add provenance/status to holding responses and summary valuation status. Existing
cost basis and ledger records never change. No migration for these corrections.
Tests use isolated accounts, missing wallets, unavailable/invalid quotes and
independently computed rounding/reconciliation examples.

Order idempotency: optional 1–100 character printable `Idempotency-Key` header;
persist a user/key unique record referencing the filled order and normalized
request side/symbol/quantity. Lock wallet before checking/creating key; replay
returns the original order before fetching a quote; changed payload returns 409.
Record and financial changes commit atomically; failures leave the key reusable.
Additive migration only, verify on disposable SQLite. Frontend generates one key
per submitted intent and reuses it after ambiguous transport failure; changing
quantity creates a new intent. No broker execution or invented pending lifecycle.

Authentication integrity: bind every access JWT to the hash of its persisted refresh
session (`sid` claim). Check session ownership/revocation/expiry on every protected
request. Existing refresh rotation, logout and password-reset revocation then revoke
associated access tokens immediately without a new schema. Legacy access JWTs lacking
sid require re-login. Do not expose raw refresh tokens in access claims. Remove
login/me/refresh wallet re-credit/fallback; only registration grants initial credit.
Wallet UI must fetch actual balance and show a failure state when retrieval fails.

Shared auth throttling: database-backed fixed-window counters, atomic dialect
upsert, keyed by server-observed client address/action/window using HMAC (no raw IP
stored). Do not trust client forwarded headers. Return 429 and Retry-After before
bcrypt/mail work; expire old counters. Per-client limits: register 10/hour, login
20/minute, recovery/resend 5/hour, verify/reset 10/10min, refresh 60/minute. Fixed
windows permit boundary bursts. Behind the current Next proxy the loopback address
shares a bucket, appropriate to private local usage; public deployment needs trusted
proxy client attribution and separately validated limits. Test shared concurrent
requests and expiry on isolated SQLite, no production PostgreSQL claim.
