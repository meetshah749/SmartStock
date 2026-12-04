# Known limitations — 4 December 2026

## Approved development database upgrade completed

The user explicitly approved the reviewed operation on 4 December 2026. No local app
or worker was running. A fresh online backup was created at
research-artifacts/backups/20261204T072623Z/pre-migration.sqlite and rehearsed again.
The additive schema was then applied to the actual existing local database. All
20 original application tables retain identical row hashes/counts; the resulting
schema has38 application tables. Integrity and schema equality passed before
adopting Alembic head f7c9b3642d66; final alembic check passed. No existing rows were
reset or deleted. SMTP remained disabled. The private approved-adoption-result.json
beside the fresh backup records the result. Earlier approval-pending/unmodified
source paragraphs below describe the state before this explicit approval/execution.

## Provider continuation supersedes earlier setup status

Groq/Marketaux are validated and local FinBERT is pinned/configured/evaluated.
Three actual Infosys news records and classified sentiment were persisted/replayed
in a disposable database. Current-news quality and complete provider coverage are
not certified. All 72 FMP Indian feature probes returned 402; no paid plan was bought.
FMP personal-use data is prohibited for model development. Upstox is awaiting
approval/token; SMTP is intentionally deferred. See PROVIDER_VALIDATION.md and
FINBERT_EVALUATION.md. The existing local DB still needs the specific adoption
approval in MIGRATION_PLAN.md. The scheduler is prepared but not running on it.

The internal implementation plan through phases 9–11 is complete for private local
research. ACCEPTANCE.md records all twelve journeys and MANUAL_TESTING.md provides
the isolated test launcher. Earlier pending-feature notes are historical, not the
current backlog.

- Upstox token/personal owner and real prediction artifacts remain unavailable; SMTP
  is intentionally deferred. Groq/Marketaux and local FinBERT are configured and
  validated within the documented scope. No paid feed/public redistribution is enabled.
- Authorized owned statement/shareholding/news imports are implemented; rights and
  URLs are user supplied, not independent fact verification. Complete licensed
  breadth, corporate events, exchange calendars and source-universe coverage remain
  unavailable. Screening uses a bounded catalog with explicit missing inputs.
- Upstox daily corporate-action adjustment is unverified. Risk and model promotion
  reject unadjusted/fixture substitutes. The strategy lab has a separately opted-in
  hypothetical weekday fixture mode, without exchange-holiday/authentic-price claims.
- Actual performance covers recorded observations in the current reset epoch only.
  It cannot reconstruct missing daily valuations. TWR remains null if any external
  flow lacks its valuation boundary. Historical risk is a distinct current-weight
  daily-rebalanced scenario; it is not actual account performance.
- Model training/promotion exists, but synthetic prediction-pipeline checks cannot
  establish real predictive quality. FinBERT has a separately measured retrospective
  human-label benchmark; current-news acceptance remains limited. Promotion is
  an explicit owner review with minimum gates, not a performance guarantee.
- Paper fills are educational, with user-defined charges. There is no broker
  routing, partial-fill engine or exchange-hours queue. Legacy positions require
  explicit venue confirmation; historical symbols/orders are preserved. Reset
  affects active simulated state and retains old orders, ledger and reset archive.
- Alerts need explicit evaluation or an operator-started worker. No scheduler is
  installed. Unknown in-flight email delivery is not blindly retried. Real SMTP
  acceptance requires a configured server and verified recipient.
- Browser JWTs use HttpOnly cookies and same-origin CSRF checks. Public deployment
  still needs explicit HTTPS origin, trusted proxy/client attribution and operational
  hardening. The CSP limits framing/object/base/form; it is not a strict script CSP.
- PostgreSQL18 migration/preservation/concurrency passed in an isolated cluster;
  high-load/multi-host production operation was not tested. The existing unmanaged
  local user database was upgraded only after the explicit approval recorded above.
- PDF is a bounded 1500-scalar-field summary prioritizing sources/method/metrics.
  Complete JSON/CSV are available. Unsupported embedded-font glyphs use explicit
  Unicode escapes. Automated accessibility checks cover tested pages/states and do
  not amount to a full accessibility certification.
