# SmartStock AI — System Architecture Specification

## Current implementation (4 December 2026)

SmartStock is a local private research and paper-trading application. The original
target architecture below is historical, not a production-readiness claim. Current
architecture, scope and acceptance live in [implementation/ARCHITECTURE.md](implementation/ARCHITECTURE.md)
and [the twelve-journey acceptance record](implementation/ACCEPTANCE.md).

Markets pagination, persistent instrument caching and incremental synchronization
are documented in [the Markets implementation and verification record](implementation/MARKETS_DATA_ARCHITECTURE.md).

Next.js16/React18, FastAPI, SQLAlchemy/Alembic and exact paise accounting are
preserved. Owned research imports, news synchronization, strategies/reports/exports,
preferences, alert jobs, fee/limit paper trading and preserved-history reset exist.
Browser JWTs use HttpOnly same-origin proxy cookies. Isolated PostgreSQL18 migration
and concurrency checks pass; local operation does not require Redis/cloud services.

Groq and Marketaux are actually validated; pinned local FinBERT has a measured
Indian-headline benchmark. FMP Indian endpoints are free-plan restricted. Upstox
approval/token is pending. Prediction pipelines/registry/promotion exist with purged
walk-forward evaluation, but no real adjusted-data prediction is activated. SMTP
is intentionally deferred. See [provider evidence](implementation/PROVIDER_VALIDATION.md).

The existing user database was additively upgraded after explicit approval, with
all original rows preserved and Alembic/schema checks passing. A fresh backup and
isolated clone rehearsal preceded the operation. Use
[MANUAL_TESTING.md](implementation/MANUAL_TESTING.md) for a disposable workspace and
[MIGRATION_PLAN.md](implementation/MIGRATION_PLAN.md) for the reviewed adoption plan.

## 1. Original target specification

SmartStock AI is a high-availability, production-grade financial market intelligence and virtual trading system. It provides real-time/delayed market quotes, interactive technical charts, AI-driven stock prediction models with explainability, backtesting engines, and a simulated ₹500 demo wallet balance system.

## 2. Core Architectural Principles

1. **Strict Data Boundary**: Virtual trading actions are strictly isolated from real broker orders. Virtual wallet balances are stored as integer paise (`₹500.00 = 50000 paise`) to prevent floating-point rounding errors.
2. **Pluggable Market Data Provider**: Market data fetching relies on an abstract interface (`MarketDataProvider`) allowing runtime hot-swapping between Polygon, Alpha Vantage, Yahoo Finance, or internal mock stream providers.
3. **Event-Driven & Cached Data Pipeline**:
   ```
   External Market Data Provider
              ↓
     Background Collector
              ↓
    Normalization Engine
              ↓
   Redis Cache Layer (Quotes/Tickers) + PostgreSQL (Historical Archives)
              ↓
   FastAPI Event Stream (WebSockets / SSE)
              ↓
   Next.js 14 Client App (React Query + Lightweight Charts)
   ```
4. **Explainable AI (XAI)**: Machine learning models (XGBoost / LightGBM) produce directional predictions (`UP`, `DOWN`, `NEUTRAL`) along with calibrated confidence scores, version IDs, and feature attribution (SHAP values).

## 3. Technology Stack Detail

- **Frontend**: Next.js 14+ App Router, TypeScript, Tailwind CSS, shadcn/ui primitives, Lucide Icons, Recharts, Lightweight Charts.
- **Backend API**: Python 3.11+, FastAPI, Pydantic v2, Async SQLAlchemy 2.0, Alembic migrations, Structlog.
- **Data Persistence**: PostgreSQL 16 (Relational models & wallet ledgers), Redis 7 (Quote caching & token blacklist).
- **Security**: Argon2id / bcrypt password hashing, JWT Access Tokens (RS256/HS256) with short lifetimes, Rotating Refresh Tokens, CORS lockdown, Rate limiting.
