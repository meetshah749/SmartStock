# Phase 2 technical specification

Baseline: Phase0/1 retained. User confirms private/local research and no paid subscription. No purchase or broker execution. Specs precede implementation.

## local-api

1. **Objective:** Local connectivity
2. **User problem:** Browse data on any configured frontend port
3. **Existing implementation:** Direct cross-origin fetch; preview3001 denied while3000 permitted
4. **Data requirements:** Existing FastAPI APIs
5. **Provider / licensing:** Private local only; no new provider
6. **Algorithm / library:** Next route proxy, no dependency
7. **Backend:** frontend/app/api/v1/[...path]/route.ts and lib/api-config.ts; fixed backend host; only required headers
8. **Database:** None
9. **API contracts:** Existing /api/v1 contracts unchanged; proxy failures 502/504
10. **Frontend:** All existing API clients reused
11. **UX behavior:** Relative API calls and actionable failures
12. **Error and empty states:** Abort, unavailable backend, oversized request, no stale cache
13. **Security:** Fixed upstream; no arbitrary URL forwarding; server-only config
14. **Unit cases:** Path encoding/header/body validation
15. **Integration cases:** Actual browser through proxy to isolated FastAPI
16. **Browser cases:** Port3100 different origin; registration/trades still reconcile
17. **Acceptance:** Existing journeys pass without widening CORS

## provider-integrity

1. **Objective:** Provider contracts and private snapshots
2. **User problem:** Identify real source, instrument and freshness
3. **Existing implementation:** Yahoo hardcoded LIVE, catalog price fallback, reverse-order bars; no cache
4. **Data requirements:** Provider quotes, exchange timestamps when supplied, historical OHLCV
5. **Provider / licensing:** Yahoo personal-research candidate; user confirmed private usage
6. **Algorithm / library:** Existing yfinance + bounded async cache; no new numerical library
7. **Backend:** base.py optional bulk/capabilities; Yahoo adapter; validation.py; async_cache.py
8. **Database:** None for transient snapshots
9. **API contracts:** Keep legacy quote shape, add provenance and canonical venue identity; no invented timestamp
10. **Frontend:** Existing indices/search/charts
11. **UX behavior:** Unknown delay/time clearly labelled; partial feeds disclosed
12. **Error and empty states:** Invalid/non-finite/OHLC rows rejected; failed requests not cached
13. **Security:** Bounded concurrency, request deduplication; no tokens in client/logs
14. **Unit cases:** Reference validation, time/order, cache TTL/dedup/cancellation
15. **Integration cases:** Mock provider errors; retain real provider separately
16. **Browser cases:** Source labels; unavailable data; proxy integration
17. **Acceptance:** No catalog financial fallback or unverified LIVE designation

## upstox-adapter

1. **Objective:** Read-only Upstox candidate adapter
2. **User problem:** Prepare a supported broker-data integration without order routing
3. **Existing implementation:** Missing; existing BaseMarketDataProvider reused
4. **Data requirements:** Instrument master, V3 snapshots and candles; V2 exchange status/holidays
5. **Provider / licensing:** Private use authorized by user and supported by documented policy; live access blocked by missing token
6. **Algorithm / library:** httpx already installed; normalized GET-only adapter
7. **Backend:** integrations/market_data/upstox_provider.py and settings/factory
8. **Database:** Instrument mapping reused by later persistent registry
9. **API contracts:** Existing quote/history APIs; optional capability restrictions
10. **Frontend:** Provider status available in discovery
11. **UX behavior:** Disabled reason visible until configured
12. **Error and empty states:** 401/403 no retry;429/5xx bounded backoff; no replacement feed
13. **Security:** Explicit token/use gate; fixed Upstox host; GET-only allowlist
14. **Unit cases:** Response mapping, OHLC/timestamp validation, retry limits
15. **Integration cases:** httpx.MockTransport; disabled mode makes no request
16. **Browser cases:** Disabled capability explanation
17. **Acceptance:** Adapter contract verified; live acceptance remains BLOCKED without credentials

## watchlists

1. **Objective:** Persistent instrument-aware watchlists
2. **User problem:** Save and revisit company research
3. **Existing implementation:** Missing; User/auth/SQLAlchemy and Phase1 shell exist
4. **Data requirements:** Curated metadata or verified quote; never require a fake price
5. **Provider / licensing:** Metadata local; market quotes use selected provider, rights unchanged
6. **Algorithm / library:** SQLAlchemy transactions + Pydantic, no extra dependency
7. **Backend:** models/watchlists.py, schemas/watchlists.py, services/watchlist_service.py, api/v1/watchlists.py
8. **Database:** Add instruments UUID/venue/symbol/optionalISIN; watchlists/user; unique membership; additive Alembic revision
9. **API contracts:** Authenticated paginated CRUD lists and members; ownership enforced before access
10. **Frontend:** New watchlists page, add-to-watchlist research control; existing navigation/states
11. **UX behavior:** Create/rename/delete with explicit confirmation, add/remove, sort/filter; no silent reset
12. **Error and empty states:** Empty list, unavailable quotes, duplicates idempotent, unauthorized404
13. **Security:** Backend user ownership, bounded collection sizes, uniqueness; no cross-user IDs accepted
14. **Unit cases:** Trim names/symbol identity/invalid quantities not relevant
15. **Integration cases:** CRUD persistence, user isolation, migrations, duplicate membership
16. **Browser cases:** Register/research/add/reload/rename/remove/delete in both browsers
17. **Acceptance:** Persistence and isolation verified; canonical UUID used, not ticker-only identity

## discovery

1. **Objective:** Market discovery and capability availability
2. **User problem:** Understand observed markets and discover research candidates
3. **Existing implementation:** Indices and curated directory only; approximate holidays
4. **Data requirements:** Finite timestamped quotes, volumes, sectors; complete licensed breadth/events absent
5. **Provider / licensing:** Upstox preferred for private use; Yahoo explicit alternative; unsupported event feeds blocked
6. **Algorithm / library:** Deterministic sorting/aggregation over disclosed tracked universe, not full-exchange statistics
7. **Backend:** services/discovery_service.py + api/v1/market.py; optional provider capabilities
8. **Database:** No market-data retention without reviewed source agreement
9. **API contracts:** /market/overview: source/retrieved time/coverage, indices, tracked movers/volume/sector proxies, missing capabilities
10. **Frontend:** Existing overview and Markets using shared components
11. **UX behavior:** Label tracked sample, sector proxies not index returns; show feed unavailability
12. **Error and empty states:** Partial quotes, zero valid prices, no events, missing year-specific calendar
13. **Security:** Bounded batch requests/cache; unauth data only in private app
14. **Unit cases:** Breadth denominator, weighted proxy assumptions, finite inputs, missing rows
15. **Integration cases:** Typed API schema, provider failure, holidays unknown
16. **Browser cases:** Responsive overview and source detail/retry
17. **Acceptance:** Internal discovery verified; licensed full breadth/sectors/events and live feed remain BLOCKED

## Gate
Acceptance follow-up (4 December): run the real browser journey through the Next
proxy, including persistent watchlist CRUD and deletion cancellation, in Chromium
and Firefox. Add API ownership/duplicate/venue-conflict checks and stream tests for
canonical-key deduplication, reference counts, cleanup, freshness and URL rejection.
Each subscriber must contribute at most one reference per canonical instrument,
even if several ticker aliases resolve to that instrument. Use isolated fixtures.

Provider adapter tests do not establish live integration. Do not move to Phase3 while critical internal tests fail. Unsupported licensed feeds and unavailable credentials must stay explicitly blocked. No public redistribution is approved.

## Updated provider/stream specification after user selection
Preferred provider is Upstox, including V3 quotes, V3 historical OHLCV and Feed V3.
The provider is GET-only, centrally rate-limited at one request/second, with bounded
429/5xx retries and a short failure circuit. REST snapshots are never labelled live.
A shared backend stream uses the official protobuf schema, LTPC mode, maintained
subscription reference counts, ping/pong, reconnect backoff and stale-feed detection.
Personal streaming access requires an authenticated application user and explicit
backend owner ID; public/production distribution via this personal adapter is disabled.
Tests use mocked official payloads and labelled benchmark data, not claimed live feeds.
Missing tokens make no authenticated upstream request; setup instructions live in
UPSTOX_SETUP.md. New protobuf dependency is solely for the official binary wire format;
existing httpx/websockets cover REST and stream transport. No broker order method exists.
