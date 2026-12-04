# SmartStock AI

Stock research and virtual trading for learning, built with Next.js, TypeScript,
FastAPI and SQLAlchemy. SQLite is the local default; PostgreSQL is supported.

For the completed private workspace, see [manual testing](docs/implementation/MANUAL_TESTING.md),
[actual provider results](docs/implementation/PROVIDER_VALIDATION.md), and
[FinBERT benchmark evidence](docs/implementation/FINBERT_EVALUATION.md).
The isolated launcher supports configured Groq/Marketaux/local FinBERT while keeping
user data disposable and market prices explicitly labelled development data.
Upstox approval is pending; SMTP is intentionally deferred. The existing database was upgraded after explicit approval, with all original rows
preserved; see [the backup/adoption record](docs/implementation/MIGRATION_PLAN.md).

## Structure

```text
frontend/  App Router pages, components, API and authentication clients
backend/   API routes, services, integrations, models, migrations and tests
docs/      Architecture, database notes, project PDFs and feature-gap review
ml/        Installable indicators, rule-based analytical models and backtesting
```

## Local setup

Use Python 3.11+ and Node.js 20.9+. No container runtime is needed.

```powershell
python -m venv backend/.venv
cd backend
.venv/Scripts/python -m scripts.init_env
.venv/Scripts/python -m pip install -r requirements-dev.txt
.venv/Scripts/python -m uvicorn app.main:app --reload --port 8000
```

On Linux/macOS use `.venv/bin/python`. In a second terminal:

```powershell
cd frontend
npm ci
npm run dev
```

Open http://localhost:3000 and API docs at http://localhost:8000/docs.
For migration baselines, secrets, package boundaries and full setup see the
[developer guide](docs/development.md). Set `NEXT_PUBLIC_API_URL` in `frontend/.env.local` to change the backend origin;
rebuild after changing it. Set both database URLs to the same PostgreSQL database
when switching from SQLite. Redis is optional for the current core flows.
Host environment variables override `.env`; `DEBUG` must be `true` or `false`.

## Checks

```powershell
cd backend
.venv/Scripts/python -m pytest -q
cd ../frontend
npm run type-check
npm run lint
npm run build
```

## Current capabilities

- Provider-backed quotes, history, search, technical indicators and comparisons.
- Virtual buy/sell orders, INR wallets in integer paise, ledger and portfolio P&L.
- Historical backtesting with supported built-in strategies.
- Optional conversational assistant: configure `AI_API_KEY`, `AI_BASE_URL` and
  `AI_MODEL` on the backend. Never expose keys through `NEXT_PUBLIC_*` variables.
- Rule-based technical signals using available history. These are not trained ML
  predictions or calibrated probabilities; price scenarios are illustrative.
- Demonstration news and sample sentiment, explicitly labelled as such.
- SMTP verification and password recovery; configure and test delivery before launch.

Virtual orders involve no real money. Production deployment still requires the
security, model evaluation and operational work listed in the review.

## Documentation

- [Implemented features](docs/features.md)
- [Developer guide](docs/development.md)
- [Architecture](docs/architecture.md)
- [Database specification](docs/database.md)
- [Feature gaps and readiness review](docs/project-review.md)

Private project. All rights reserved.
