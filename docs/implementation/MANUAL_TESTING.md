# Manual testing — 4 December 2026

## Use your preserved existing account

The approved database upgrade is complete. To run the configured local app with
your existing account, open two foreground PowerShell terminals.

Backend:

```powershell
Set-Location D:\SmartStock\backend
$env:DEBUG = 'false'
$env:SMTP_HOST = ''
.venv\Scripts\python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Frontend (the production build is already prepared):

```powershell
Set-Location D:\SmartStock\frontend
$env:BACKEND_API_URL = 'http://127.0.0.1:8000'
npm run start -- -p 3000
```

Open http://127.0.0.1:3000 and sign in. The configured app passed root/health HTTP200
and unauthenticated account/report HTTP401 checks after the upgrade. No test account
was inserted into your existing database. Upstox quotes and eligible live paper
fills remain unavailable until approval/token; use the isolated fixture workspace
below to exercise the entire paper-trading journey immediately. Ctrl+C stops each
foreground server. The scheduler remains opt-in and no SMTP delivery is started.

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

## Configured research in the same isolated workspace

Default --fixture disables external providers. To test the now-configured Groq,
Marketaux and local benchmark-evaluated FinBERT while preserving your existing DB:

```powershell
Set-Location D:\SmartStock\backend
.venv\Scripts\python -m scripts.manual_test --fixture --configured-research --build
```

Both servers bind 127.0.0.1. Register a temporary account, open an Infosys stock page,
click Sync Marketaux news, inspect exact source/time/sentiment, then test report
explanations/exports and general assistant queries. Real API calls consume free
quota; an exhausted local/provider budget is explicitly reported. Prices and paper
fills remain DEVELOPMENT DATA while Upstox is pending. SMTP and prediction artifacts
stay disabled. No fixtures become real prediction/risk inputs. Stopping discards
temporary accounts/articles/trades; local provider budget and downloaded models
remain. No existing development database modification or approval is needed for
this separate temporary workspace. The existing database upgrade has now been explicitly approved and completed;
see MIGRATION_PLAN.md. Do not reset or re-stamp it.

The providers are no longer all unconfigured: see PROVIDER_VALIDATION.md and
FINBERT_EVALUATION.md. FMP Indian coverage is plan-restricted; Upstox is pending and
SMTP intentionally deferred. Historical setup notes below are superseded here.

Run an isolated workspace from PowerShell:

```powershell
Set-Location D:\SmartStock\backend
.venv\Scripts\python -m scripts.manual_test --fixture --build
```

Open **http://127.0.0.1:3100** and register a temporary account. Keep the terminal
open; Ctrl+C stops both servers. Ports 3100 and 8011 must be free. This launcher
uses a disposable SQLite database, explicitly selected DEVELOPMENT DATA, a random
signing key, and disabled SMTP, external AI and model artifacts. It never loads or
resets your existing application database. Accounts and test activity disappear
when stopped. Omit `--build` only when the current frontend is already built.

For a fresh installation, install `backend/requirements-dev.txt` into the backend
virtual environment and run `npm ci` in frontend first. Optional ML research
dependencies are needed for offline training, not for this manual workspace.

## Journey checklist

1. **Account:** register with all required consents, finish onboarding, open Profile,
   sign out and sign back in. Protected routes should return to login. Reloading
   should preserve the session; no access or refresh JWT belongs in localStorage.
   Email delivery remains unavailable in this isolated mode.
2. **Discovery:** search TATASTEEL, navigate Markets and a stock page, inspect data
   provenance and freshness. Quotes are development examples. Missing events,
   complete exchange breadth and provider coverage should remain unavailable.
3. **Watchlists:** create, rename, add/remove stocks, change venue, delete and reload.
   A second account must not see the first account's lists.
4. **Research:** inspect chart periods and technical-indicator warmup. In Sourced
   research, import authorized statement/shareholding JSON using the displayed
   schemas, scope and publication dates. Fixture imports require explicit visibility
   and stay excluded from real analytics. Missing facts must remain unavailable.
5. **Predictions:** inspect 1/5/20-session controls, provenance and unavailable state.
   This workspace has no promoted real model. Rule-based signals are separate from
   trained predictions and must never appear as calibrated model probabilities.
6. **News:** confirm the overview shows your authorized imports or an empty state.
   Import a permitted article excerpt in research. Source/time should persist;
   sentiment remains unavailable without configured local FinBERT. There is no
   fabricated default news feed or inferred score for absent sentiment.
7. **Screen/compare:** save and reopen a screen, compare 2–6 stocks, vary annual/
   quarterly and consolidated/standalone inputs. Missing financial/sentiment values
   must not match filters. Results describe a bounded catalog, not the whole market.
8. **Alerts:** create price, RSI14, volume and percentage-change rules; evaluate,
   inspect inbox/preferences and reload. First evaluation establishes a baseline;
   unchanged data does not create a crossing. Email requires real SMTP and a verified
   recipient. No background worker is installed automatically.
9. **Paper trading:** inspect the INR 500 initial balance, set simulation fees,
   buy/sell, create/cancel/evaluate limits, and reconcile cash, reservations and
   charges. Repeated retries must not double-fill. Confirm a legacy holding's venue
   only when known. Type RESET VIRTUAL ACCOUNT to reset active paper positions;
   old orders, ledger and a permanent reset archive must remain available.
10. **Portfolio:** capture equity observations, inspect performance, allocations and
    reports. Observed account performance uses saved observations. Historical risk
    needs adjusted history and must remain unavailable for this fixture source;
    a hypothetical risk scenario is distinct from actual account returns.
11. **Strategy Lab:** save/edit/import/export a strategy. Explicitly opt into
    development-data simulation, run a dated TATASTEEL buy-and-hold example, reuse
    saved settings and export JSON/CSV/PDF. Check the fixture notice, assumptions,
    exact-session benchmark and costs. A simulation is never a forecast.
12. **Reports/settings:** create stock, portfolio and risk reports, reopen, ask about
    saved fields and export JSON/CSV/PDF. User notes remain labelled. Try deleting
    ordinary reports; reset archives are permanent. Save research defaults and verify
    preferred workspace, statement scope, prediction horizon and news ordering.

Repeat core pages in light/dark themes at 390, 768 and 1440px. Check keyboard focus,
long content, loading, empty, provider-error and retry states. Do not interpret an
explicit unavailable result as permission to substitute fabricated financial data.

## Existing data and real sources

The existing local database was inspected read-only and has no Alembic revision.
It was **not reset, stamped or migrated**. Its local startup compatibility path
creates missing additive tables and the alert metric column; it does not establish
a managed migration history. Do not blindly run baseline migrations over existing
tables. New or already Alembic-managed deployments use `alembic upgrade head` after
backup and review. Revision `f7c9b3642d66` follows `e6b8a2531c55`.

For configured-source operation, follow [UPSTOX_SETUP.md](UPSTOX_SETUP.md) and
[REQUIRED_CONFIGURATION.md](REQUIRED_CONFIGURATION.md), using backend-only secrets.
Upstox token/owner and promoted real prediction artifacts remain unavailable; SMTP
is intentionally deferred. Groq/Marketaux and local FinBERT have actual acceptance
evidence in PROVIDER_VALIDATION.md and FINBERT_EVALUATION.md. Upstox daily adjustment
and actual prediction quality remain unverified. Private local research is the approved scope; public redistribution
and commercial operation are outside this acceptance.
