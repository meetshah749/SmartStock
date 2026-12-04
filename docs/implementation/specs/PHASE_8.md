# Phase 8: extend the existing virtual trading engine

Preserve existing orders, cost basis, wallet balances, optional idempotency and
buy/sell endpoints. No broker orders, exchange-fee claims or database resets.

Implement user-owned versioned simulation fee schedules (flat paise plus integer
basis points, HALF_UP per fill); default explicitly free simulation. Freeze the
schedule and source provenance per execution. Buy cost basis includes charges;
sell realization deducts charges. Wallet movement equals notional plus buy fees or
notional less sell fees. Reject charges exceeding sale proceeds.

Persist separate limit intents with canonical Instrument identity, frozen fee
schedule, quantity, limit price, reservation, client key and PENDING/FILLED/CANCELLED
state. Existing filled Order records keep their original meaning. Wallet locking
serializes placement, fills, cancellation, fee changes and ordinary market orders.
Pending buys reserve worst-case limit notional plus charges; pending sells reserve
owned shares. Reservations constrain every execution path without moving ledger
cash. Cancellation releases the reservation exactly once. Explicit evaluation only;
no scheduler, partial fills, market hours or exchange execution guarantee is claimed.
Fresh sourced quotes must cross the limit; explicit development-fixture quotes may
exercise simulation but remain labelled. No fallback to missing/stale real quotes.

Add authenticated APIs and portfolio controls with loading, empty, error/retry and
success states. Owned immutable equity snapshots preserve exact current valuation,
cash, invested basis, realized P&L and source disclosure; they are observations,
not a reconstructed historical return series. Never invent a snapshot on failure.

Use one additive migration for new tables only, tested on disposable SQLite with
preservation and metadata comparison. Tests independently reconcile fees, fractional
paise rounding, cost-basis liquidation, reservations, repeat/concurrent fills and
cancellations, idempotency, ownership and source failure. PostgreSQL acceptance
remains separate. Browser tests use only the disposable fixture backend.
