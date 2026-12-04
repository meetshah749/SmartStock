# Architecture - 3 December 2026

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

## Latest configured-provider checkpoint

Groq and Marketaux are configured and actually validated. FinBERT is downloaded,
checksum-pinned, locally configured and measured on300 published human-labelled
Indian headlines: balanced accuracy 0.753333, macro F1 0.754897, log loss 0.690745.
See PROVIDER_VALIDATION.md and FINBERT_EVALUATION.md for evidence and limits.
FMP authenticates for the US control, but all 72 Indian feature queries returned 402;
no Indian fundamentals/actions adapter was activated. Its personal terms prohibit
model development, independently of endpoint access. Authorized imports remain.
Upstox approval/token is pending; SMTP is intentionally deferred. No production
prediction artifact is activated. Local scheduler is prepared, not auto-installed.
Existing development DB remains untouched pending the specifically requested approval;
backup and clone rehearsal passed(MIGRATION_PLAN.md). Historical unconfigured/pending
descriptions below are earlier checkpoints, superseded by this paragraph.

## Completion architecture — 4 December 2026

This checkpoint supersedes historical pending-feature descriptions below.
SavedDocument stores owned versioned strategies, immutable reports, published
shareholding revisions and research defaults. Additive revision f7c9b3642d66 adds
saved_documents, holding_identities and price_alerts.metric after e6b8a2531c55.
The existing unmanaged local DB was only inspected read-only; no reset or stamp.

Browser auth terminates in the same-origin Next proxy: HttpOnly SameSite=Strict
cookies, backend bearer injection, stripped JWT response bodies, refresh rotation
and mutation origin checks. JWTs are removed from legacy localStorage. Configure
SMARTSTOCK_PUBLIC_ORIGIN for a TLS reverse proxy; HTTPS cookies are Secure. Backend
bearer clients remain supported. Public trusted proxy attribution is deployment work.

Exports are ownership checked; CPU PDF work runs in a thread pool with bounded
summary size. JSON/CSV retain the complete saved record; CSV neutralizes formulas.
Source manifests label supplied URLs as unverified. Financial assistant responses
use deterministic source facts; saved-report explanations only inspect owned fields.
Performance uses saved equity observations and explicit external-flow boundaries.
Paper reset archives state, preserves all historical orders/ledger, cancels intents
and starts a new observation epoch. Offline model promotion binds evaluated manifest
hashes; no artifact is activated automatically. No worker/scheduler is auto-installed.

## Historical implementation notes

## Runtime and boundaries
Next.js 16.5 App Router, React 18, strict TypeScript, Tailwind 3, next-themes,
Lucide SVG icons and Recharts in frontend/. Shared root layout wraps AuthProvider,
Header, Footer and StockAssistant. Routes live in app/; no src/ directory.
Browser fetches use lib/api-config.ts and a build-time public API origin.

FastAPI routes in backend/app/api/v1 delegate to named services. Pydantic schemas
validate requests. SQLAlchemy async sessions support SQLite locally and PostgreSQL.
Wallets, ledger entries, holdings and realized P&L store integer paise. Orders acquire
a wallet write lock before changing holdings. Pure indicators, rule-based scores
and next-open backtesting live in the installable smartstock_ml package.

## Persistence
User, profile, consent, recovery/refresh tokens, wallets/ledger, portfolio/holdings,
orders/trades and saved backtest runs are active models. Legacy stock/price/role
models are retained; their existence does not prove ingestion or RBAC functionality.
Alembic has an empty initial revision and a create-application-tables revision.
Startup's compatibility initializer is for local legacy databases. Use reviewed
migrations for additions; do not stamp, drop or recreate an existing user database.

## Authentication and isolation
JWT HS256 access tokens identify users; refresh tokens are persisted and rotated.
Backend get_current_user checks user existence/active status. Admin endpoints add
admin authorization. Browser tokens are stored in localStorage, an XSS exposure.
Password reset revokes refresh tokens; existing access tokens remain valid until
expiry. Shared throttling and verification attempt limits need implementation.
ProtectedRoute is a UX gate; backend ownership checks are the security boundary.

Integrity follow-up: access JWT sid now binds to an owned active persisted refresh
session, so logout/reset/rotation revoke associated access. Database-backed fixed
window auth buckets share limits across workers. OrderIntent persistence references
filled orders, with a unique user/key and atomic commit under the existing wallet
lock. Portfolio valuation and wallet absence return unavailable, never fabricated
cash or purchase-price market values. Two additive migrations add only these tables.

## Providers
Factory selects Yahoo Finance, credential-dependent TrueData, or explicitly selected
benchmark fixtures. Public provider data is not guaranteed live or licensed for
redistribution. News is a demonstration service. Signals are deterministic technical
rules, with no trained model registry or calibration. Optional conversational LLM
and SMTP require backend-only credentials. No credentials were read for this audit.

## Decisions
Preserve this modular monolith and UI stack. Extend existing services and contracts;
no separate prototype, microservices, database replacement or React upgrade in Phase 1.
Use the existing design tokens to reach all pages. Add persistence with Alembic and
ownership tests when the relevant phase begins. Do not add routes for absent features.

Phase 8 extension: trading_policy shares exact fee, reservation and source checks
between the existing trading_service and simulation_service. Separate limit_intents
preserve the meaning of legacy filled orders. execution_snapshots freeze fee/source
metadata and canonical IDs for new fills; legacy holdings remain symbol-based.
simulation_fee_schedules are owned/versioned; equity_snapshots are immutable current
observations. Wallet locking covers all execution paths and admin adjustments;
reservations constrain spendable cash/shares without changing ledger balances.
Portfolio risk remains a historical scenario, independent of equity observations.
