# SmartStock AI — System Architecture Specification

## Implementation status (3 December 2026)

The sections below preserve the original target architecture. Several described
capabilities are planned, not implemented: trained ML/SHAP, ingestion workers,
shared Redis caching, token blacklisting and a continuous live tick pipeline.
See [the implemented feature inventory](features.md), [developer guide](development.md),
and [feature coverage and release gates](project-review.md) for current status.

The implemented stack is Next.js 16/TypeScript, FastAPI and SQLAlchemy, with SQLite
as the local default and PostgreSQL support. Market adapters target Yahoo and
TrueData, with explicitly labelled development fixtures. News is demonstration
content. Prediction and comparison use technical rules, not trained ML models.
The optional assistant calls a configured compatible LLM endpoint.

API routers live consistently under `backend/app/api/v1/`; business logic lives
under `services/`, provider adapters under `integrations/market_data/`, and data
contracts under `models/` and `schemas/`. All frontend requests use the shared API
origin in `frontend/lib/api-config.ts`. Static comparison routes register before the
generic stock-details route.

Virtual orders lock the user's wallet before reading positions and commit
balance, ledger, holdings, orders and trades in a single transaction. Monetary
values use integer paise; liquidation allocates from the exact remaining cost.
PostgreSQL concurrency and load testing remain release requirements.

Fresh databases can be initialized with `python -m alembic upgrade head` from
`backend/`. The previous initial revision was empty; the new revision creates
the application tables. Existing databases need schema reconciliation before
baselining, as described in the review. Local startup retains compatibility
initialization; it is not a production migration workflow.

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
