# Markets data architecture and verification

Implemented 4 December 2026 on `main`, as requested after confirming that the
repository had no open PR. No new PR, paid service, database migration, or runtime
dependency was introduced. The pre-existing `frontend/app/globals.css` edit is
preserved outside these commits.
The existing FastAPI minimum is raised to 0.121 for function-scoped authentication
dependencies; the tested environment already runs FastAPI 0.165.

## Audit findings

- `/stocks` downloaded all 136 curated directory entries and rendered every card.
  Its `Promise.all` delayed those cards until `/stocks` returned eight sequential
  provider quote calls. Only eight companies received quotes; the page was not
  downloading exchange-wide prices. Directory metadata came from an in-process
  catalogue, not a database query.
- Component-local effects repeated directory, quote and index requests on every
  remount. Browser refresh/navigation discarded all Markets data. A background
  failure cleared the directory state. No persistent market cache existed.
- `StockSearch` already debounced provider-wide searches by 250 ms and cancelled
  obsolete results. Exchange filtering happened after the full download. There
  was no directory sorting or pagination.
- Providers were already process singletons. `AsyncTTLCache` already bounded and
  deduplicated provider requests; Upstox already had rate pacing, 429/5xx retries,
  authentication failure handling and a circuit breaker. These were reused.
- Upstox instrument resolution deep-copied and linearly scanned the whole master
  for every symbol. Concurrent lookups now share an index with the master's remaining
  TTL and return independent row copies. Search still uses the existing directory
  adapter; no instrument-master expiry or entitlement checks are bypassed.
- The Upstox feed already decoded V3 protobuf LTPC frames, reference-counted
  subscriptions and bounded browser fan-out. Markets never connected to it.
  Existing stream queues could discard old frames without replay or gap detection.
  The new Markets transport reads a separate bounded checkpoint log.
- The existing personal WebSocket requires a first-message JWT. Browser auth uses
  same-origin HttpOnly cookies, and the Next proxy forwards HTTP response streams,
  so SSE fits this application without exposing tokens or adding a socket proxy.

## Data flow

```text
Curated directory -> /market/catalog (10 records + cursor) -> shared query store
Upstox V3 feed -> existing normalizer/reference-counted subscriptions
              -> MarketHub state + 2,000-event replay log
              -> /market/events SSE through authenticated Next proxy
              -> shared query store -> batched IndexedDB transaction -> memoized cards
Other authorized snapshot adapters -> shared 30-second refresh -> same MarketHub
Unavailable SSE -> bounded /market/changes reconciliation polling
```

`/market/catalog` searches and sorts the complete curated directory before slicing
the page. Supported sorts are symbol, company name and sector; there is deliberately
no misleading exchange-wide price sort over a partially quoted directory. Provider
search still reaches provider-supported listings beyond the curated directory.
Cursor fingerprints include the directory content version, query, exchange and
sort. Changed/invalid cursors return 409. Directory changes reset loaded pages.

Two Intersection Observers prefetch at 450 px and append near the end at 50 px.
Prefetched records are cached without rendering them. Requests for the same query
are shared, including overlap between prefetch and append. Cards disable automatic
Next route prefetch, preventing each newly visible card from prefetching a research
route. Query pages and scroll positions survive client navigation in bounded memory.
The present 136-entry catalogue does not warrant a virtualization dependency; a
future exchange-wide directory should add a measured windowing strategy.

## Client storage

The small IndexedDB API surface uses the browser API directly rather than adding
Dexie/idb and a second query framework. A `useSyncExternalStore` query store supplies
stable shared snapshots and preserves unchanged record identities for memoized
cards. No dependency was introduced.

`smartstock-market`, schema 2, contains:

- `records`: allowlisted market fields, keyed once by canonical `NSE:<symbol>` ID.
- `pages`: query/cursor memberships, directory version, fetch timestamp and last
  applied synchronization version/sequence. Quotes and repeated search memberships
  do not duplicate entire instrument records on disk.

Memory retains at most 20 inactive/active query entries under normal single-view
use. Storage retains at most 100 page memberships and 500 canonical records. Page
eviction uses fetch age; pages expire after seven days. Queries under 60 seconds
reuse directory pages; older entries render immediately and revalidate in the
background. Visible prices synchronize independently of directory expiration.
Writes coalesce for 750 ms into a single transaction. Expired/corrupt page data is a
cache miss; unavailable IndexedDB or quota failures leave the in-memory UI usable.
Schema migrations discard reconstructible cache data. No localStorage dataset,
authentication token, provider credential or account record enters this database.

Index requests share in-flight work and cache only validated, nonempty arrays for
30 seconds in memory. Search requests share in-flight work only, retaining their
existing debounce, cancellation and working retry semantics.

## Backend state and synchronization

Each provider instance owns one `MarketHub`. Concurrent and overlapping subscription
snapshots share per-instrument 30-second freshness/cooldown state under one refresh
lock, using native bulk quotes where available. At most 100 verified curated symbols
are accepted per client. Viewport observers request only nearby companies, debounced
by 300 ms. Upstox's existing aggregate 500-instrument limit still applies.

The hub normalizes stable directory IDs, merges provider fields, rejects older
timestamps and omits unchanged values. Upstox LTPC ticks recompute session change
from previous close.
An initial REST failure does not prevent valid feed ticks from creating the first
quote: verified subscription mappings supply catalogue identity, while only the
provider tick supplies prices. A valid tick clears the transient failure state.
A server epoch plus directory version identifies state; monotonic sequence numbers
identify changes. Each response includes the requested
`from_sequence` and the current cumulative sequence, so unrelated instrument events
can be skipped without treating global sequence gaps as missing stock ticks.

Replay returns only relevant changed fields. Unknown epochs, future checkpoints or
history older than 2,000 events return a controlled snapshot of the subscription.
Missing BroadcastChannel checkpoints ask the tab leader for a current snapshot.
Duplicate/older frames cannot roll prices back. A fresh browser runtime intentionally
requests a current bounded snapshot instead of assuming every persisted page and
checkpoint committed atomically before the previous browser exited.

SSE batches at 250 ms. A configurable `MARKET_HEARTBEAT_SECONDS` (default 20, range
15–30) reports transport health, provider/market status, version and checkpoint.
An unchanged heartbeat has no quote records or updates and never downloads the
directory. Snapshot providers and a stalled upstream use the shared 30-second quote
refresh policy; healthy Upstox streaming uses ticks instead. Market status is cached
for 30 seconds; no holiday or closed-session status is invented.

The HTTP connection rotates after 60 seconds, below the existing proxy's 90-second
timeout. A five-second subscription release grace period avoids tearing down the
upstream during navigation or transport rotation; shutdown cancels release tasks.
The existing upstream reconnection backoff now has jitter.

Clients enforce a 40-second checkpoint watchdog and 70-second total stream timeout,
reconnect with jitter, and retain data on failures. Failed streaming uses incremental
polling with bounded 15–30 second exponential backoff (plus 20% jitter). Online and
visibility events restart synchronization; hidden/offline pages suspend it. Timers,
readers, observers, channel listeners and subscriptions are released on cleanup.
Health labels distinguish snapshots, stale/provider outage, reconnecting, offline,
paused, closed and fresh live data. Individual aged quotes are labelled stale.

Web Locks elect a leader for identical viewport subscriptions across tabs;
BroadcastChannel carries updates and join/recovery snapshots. Different viewport
subscriptions may use separate connections. Browsers without these APIs use one
connection per mounted tab, with backend provider deduplication still active.

Upstox quote/replay/SSE endpoints require the active configured personal owner and
retain the provider's private-use, non-production restrictions. The proxy supplies
the bearer token from HttpOnly cookies. No personal feed is made public. The legacy
personal WebSocket remains compatible with existing consumers.

## Measurements and test methodology

Measurements use production Next builds, Playwright, a 1440×1000 viewport and
intercepted directory/index responses delayed by 200 ms. Values are individual local
samples, not latency guarantees. Baseline quotes and indices were empty arrays;
after-change SSE was deliberately denied, isolating directory/cache performance.
Request/payload counts below cover directory/index/legacy list HTTP requests until
the first cards became visible, including any prefetch started in that interval.
They exclude auth, static assets, transport headers/compression and SSE handshakes.
The test separately records SSE attempts. Payload figures are JSON body bytes.

| Chromium measurement | Before | After |
| --- | ---: | ---: |
| Cold visit to visible cards | 808 ms | 827 ms final sample; 597–831 ms across runs |
| Repeat full navigation/refresh to visible cards | 534 ms | 439 ms final sample; 204–439 ms across runs |
| Cold directory/index/list requests | 3 | 3 (includes next-page prefetch) |
| Cached directory/index/list requests | 3 | 1 (indices); zero directory requests |
| Cold requested JSON body bytes | 36,976 | 6,228 |
| Cached requested JSON body bytes | 36,976 | 2 |
| Initially rendered company cards | 136 | 10 |
| Reported JS heap | 10,000,000 bytes | 10,000,000 bytes |
| Automatic price updates | None on this page | Final mock channel-frame-to-observed-DOM: 51 ms Chromium, 88 ms Firefox |

Chromium's rounded `performance.memory` values do not establish a memory improvement;
Firefox does not expose that API. No memory reduction is claimed. Firefox after-change
final samples were 693 ms cold and 320 ms cached, with 10 cards. An earlier Firefox
sample requested only the first catalogue page before timing completed; prefetch
scheduling can change the requests counted in that observation window.
No comparable Firefox baseline was recorded. Live provider-to-UI latency was not
measurable without an entitled live feed. Cold timings vary and do not demonstrate
a consistent cold latency improvement; the repeat visit, payload and card-count
improvements are the measured architectural benefits. Mock update timings include
Playwright observation overhead and exclude both provider delivery and networking.
The final samples ran alongside another regression worker, while the original
baseline was isolated; timings are therefore indicative rather than a statistical
performance comparison. Request counts, JSON bytes and rendered-card counts are
the more directly comparable measures.

Automated evidence covers empty/persistent/unavailable caches, refreshes, infinite
scrolling, duplicate pagination prevention, global filtering/sorting, incremental
updates, duplicate frames, no-change heartbeats, replay gaps, SSE cleanup, transport
failure/reconnect, offline recovery, tab leader recovery, closed status and personal
owner authorization. Synthetic price frames and the disposable benchmark provider
are test fixtures only; production fallbacks do not invent prices.

A separate bounded probe of the locally configured Yahoo adapter returned zero valid
TCS quotes in 1,675 ms and `provider_unavailable=true`, with no substituted record.
Upstox token and personal owner are both unconfigured. Therefore actual Upstox feed
delivery, market-session timing and provider-to-DOM latency remain unverified.

## Running verification and local configuration

```powershell
cd backend
.venv/Scripts/python.exe -m pytest -q
.venv/Scripts/python.exe -m ruff check app/services/market_sync_service.py app/services/market_data_service.py app/api/v1/market.py app/core/config.py app/integrations/market_data/upstox_provider.py app/integrations/market_data/upstox_stream.py tests/test_market_sync.py
cd ../frontend
npm run type-check
npm run lint
npm run build
node node_modules/@playwright/test/cli.js test
```

Browser tests launch a disposable database and explicit benchmark provider, leaving
the local user database and provider credentials untouched. GitHub CLI is installed
but unauthenticated; Git transport authentication works. No Chrome DevTools or Context7
integration is available; local Playwright and installed Next documentation were used.
The host environment sets `DEBUG=release`, which is invalid for the existing boolean
setting; the isolated test harness overrides it. A manual backend launch needs a valid
boolean environment value. No `.env` secrets were changed.

Configure `UPSTOX_ACCESS_TOKEN`, `UPSTOX_PERSONAL_USER_ID`, private market usage and
provider entitlements according to [UPSTOX_SETUP.md](UPSTOX_SETUP.md) to validate an
actual personal live feed. For local state ownership, run one backend worker. Multiple
independent workers intentionally use different epochs and require snapshot recovery;
cross-worker feed sharing is not provided. A public/multi-worker deployment needs an
entitled provider and explicit shared-state architecture review, not an implicit Redis
dependency. Existing Next 16 emits its React 18 deprecation warning; no unrelated
framework upgrade is included.

## Changed files and validation scope

| Files | Purpose |
| --- | --- |
| `backend/app/services/market_sync_service.py` | Versioned catalogue, shared snapshots, state merging and replay |
| `backend/app/api/v1/market.py` | Catalogue, authenticated SSE and incremental polling; authentication DB session released before streaming |
| `backend/app/integrations/market_data/upstox_stream.py` | Hub observers and upstream reconnect jitter |
| `backend/app/integrations/market_data/upstox_provider.py` | Shared indexed instrument lookup, eliminating repeated whole-master copies/scans |
| `backend/app/services/market_data_service.py` | Hub task cleanup on application shutdown |
| `backend/app/core/config.py`, `.env.example` | Validated heartbeat setting |
| `backend/requirements.txt` | Minimum FastAPI version supporting function-scoped dependency cleanup |
| `frontend/lib/market-cache.ts` | Versioned, bounded normalized IndexedDB storage |
| `frontend/lib/market-store.ts` | Shared queries, batched partial updates and synchronization lifecycle |
| `frontend/lib/market-client.ts` | Shared in-flight array requests and validated index cache |
| `frontend/app/stocks/page.tsx` | Progressive cards, viewport interests, full-directory controls, scroll and honest health labels |
| `backend/tests/test_market_sync.py` | Pagination, replay, outages, authentication and SSE cleanup checks |
| `frontend/e2e/market-performance.spec.ts` | Browser reliability checks and reproducible controlled measurements |
| `frontend/e2e/workspace.spec.ts` | Updated Markets fixture/API contract and outage regression |
| `docs/architecture.md`, this record | Current architecture, evidence and limitations |

The full backend regression run passed **142 tests**, with the isolated PostgreSQL
acceptance check skipped because its dedicated URL is not configured. The subsequent
targeted run, including newly added owner/cleanup, feed-only bootstrap and master-index
checks, passed **29 tests** across market synchronization, upstream streaming and
Upstox contracts. Ruff passed for all changed
Python modules. The production build, TypeScript checking and frontend ESLint passed.
Whole-tree backend Ruff reports pre-existing findings, including an unused variable
in `tests/test_trading.py`; unrelated files were left unchanged.

The final full Playwright run exercised **62 scenarios** in Chromium and Firefox:
**61 passed**, and the existing Firefox completion journey timed out at its
five-second homepage preferred-workspace assertion while multiple homepage regions
were still loading. That same complete journey **passed on an isolated retry**
(1.3 minutes). Earlier full runs also passed it. This is recorded as a parallel-run
timing limitation, not a clean 62/62 single-run result. Every Markets scenario,
including navigation scroll restoration and corrupted-cache recovery, passed in
both browsers. No unrelated preference logic or test timeout was changed.

Focused implementation commits on `main`:

- `f3fb12b`: centralized snapshot state and replayable personal feed synchronization.
- `3f79d83`: FastAPI minimum for scoped stream authentication.
- `7dd8e40`: progressive client queries, persistent normalized cache and resilient updates.
- `71cd9d4`: feed-only quote bootstrap after REST failure and stable price-row height.
- `e24e09e`: indexed Upstox instrument resolution.

Repository: [meetshah749/SmartStock](https://github.com/meetshah749/SmartStock).
The user authorized direct work on `main` because no open PR existed; there is no PR
description to update. All pushes are ordinary fast-forward updates.
