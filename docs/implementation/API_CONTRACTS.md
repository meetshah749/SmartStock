# API contracts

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
