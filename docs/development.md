# Developer guide

## Repository map

```text
backend/
  app/
    api/v1/                 HTTP routes and dependency wiring only
      router.py             explicit registration and static-route precedence
    core/                   typed environment settings, security and logging
    database/               declarative base, sessions and legacy schema support
    integrations/market_data/ provider adapters and labelled fixture data
    market/                 equity directory, symbol aliases and session calendar
    models/                 SQLAlchemy persistence models by domain
    schemas/                Pydantic request/response contracts
    services/               application workflows, data access and integrations
  alembic/                  immutable schema revision history
  scripts/                  explicit local setup/account-maintenance commands
  tests/                    API, persistence and workflow regressions
  requirements.txt          runtime dependencies and editable sibling ML package
  requirements-dev.txt      runtime dependencies plus test/lint tools
frontend/
  app/                      Next.js routes; page/layout filenames follow Next.js
  components/
    assistant/ auth/ layout/ market/ theme/ trading/
  lib/                      auth-context.tsx and api-config.ts
ml/
  src/smartstock_ml/         pure indicators, analytical models and backtesting
  tests/                    numerical tests independent of API/database settings
docs/                       feature inventory, architecture, review and research
```

## Install and run

Use Python 3.11+ and Node.js 20.9+. Start in the repository root:

```powershell
python -m venv backend/.venv
cd backend
.venv/Scripts/python -m scripts.init_env
.venv/Scripts/python -m pip install -r requirements-dev.txt
.venv/Scripts/python -m alembic upgrade head
.venv/Scripts/python -m uvicorn app.main:app --reload --port 8000
```

Run the migration command only against a new empty database, or an existing
database already managed by these revisions. For databases previously created by
startup, follow [the baseline procedure](project-review.md#migration-procedure).

In a second terminal, from the repository root:

```powershell
cd frontend
npm ci
npm run dev
```

On Linux/macOS replace `.venv/Scripts/python` with `.venv/bin/python`.
Dependency installation runs from `backend/` because its requirements install
the sibling `../ml` package. Production installs use `requirements.txt`.

## Configuration and secrets

- `python -m scripts.init_env` creates missing `backend/.env` and
  `frontend/.env.local` from the examples. It generates a random signing key and
  preserves existing files. It never prints secret values.
- Existing backend env files must contain a `SECRET_KEY` of at least 32 characters.
  There is no signing-key fallback in source. Keep a stable private key per
  environment; changing it invalidates existing signed sessions.
- `Settings` in `app/core/config.py` is the backend configuration boundary.
  Host environment variables override env files; ensure `DEBUG` is a boolean.
- Keep database credentials, SMTP passwords, TrueData credentials and AI keys
  in backend environment settings. Empty example values are intentional.
- Only public browser configuration belongs in `frontend/.env.local`.
  `NEXT_PUBLIC_*` values are embedded in client bundles and must never be secrets.
- Local env files, database backups and Python package metadata are ignored.
  Existing secrets must not be copied into docs, tests, screenshots or commits.
- CI generates its own temporary signing key; tests use isolated configuration.

## Review boundaries and naming

HTTP handlers validate/delegate; application workflows live in `*_service.py`.
ORM models live in `models/`, API contracts in `schemas/`, and provider code in
`integrations/`. Numerical models take supplied data and belong in the installable
ML package. The ML package must not import backend code, read env files, access a
database or fetch network data. Runtime model inference and training should remain
separate when training is implemented.

Python modules use descriptive snake_case names. React components use PascalCase
and live under the relevant feature folder. Next.js `page.tsx` and `layout.tsx`
names are framework conventions. Update imports in the same commit as a move;
avoid compatibility shims that conceal stale callers.

Historical role/market ORM declarations remain for database-schema compatibility.
Authorization uses `User.is_admin`; these declarations are not evidence of extra
live product features. Removing persisted tables requires a separately reviewed
data migration. Old migration files remain unchanged when code modules move.

## Checks

From `backend/`:

```powershell
.venv/Scripts/python -m pytest -q
.venv/Scripts/python -m pytest ../ml/tests -q
.venv/Scripts/python -m ruff check app scripts ../ml/src ../ml/tests
.venv/Scripts/python -m ruff format --check app scripts ../ml/src ../ml/tests
```

From `frontend/`: `npm run type-check`, `npm run lint`, `npm run build`, and
`npm audit`. Lint currently retains React effect/dependency warnings; do not
introduce new ones. CI runs the same checks and validates fresh database migrations.

## Account maintenance

From `backend/`, run `python -m scripts.manage_users --help`. `list` reads the
configured database; `promote --email ...` changes an existing user's admin role.
`create-demo --email ...` creates an ordinary development account with a prompted
password, or `DEMO_USER_PASSWORD` from the environment. There are no known default
passwords or automatically created admin accounts. These commands do not run on import.
