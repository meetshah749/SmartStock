## Overview redesign gate

Final full browser run: 50 passed (3.9 minutes), Chromium/Firefox. Both themes at 1440/768/390 inspected; Chromium axe checks passed. Production acceptance build, TypeScript and lint passed. New coverage exercises owned cash, actual source history, keyboard inspection and removal of stale chart data on failure. See OVERVIEW_REDESIGN.md.

# Test strategy and baseline

## Latest executed gate

Final model-runtime metadata/PDF Unicode guard review passed12focused document/ML
checks(22.97s). Optional LightGBM pipeline execution was repeated and its installed
runtime version is now recorded in the manifest; fixtures remain unpromoted.
Configured existing-data startup/root/health passed without inserting test users;
unauthenticated account/report boundaries remain401. The user's actual approved
schema adoption and all original row preservation are recorded in MIGRATION_PLAN.md.

PR #12(https://github.com/meetshah749/SmartStock/pull/12) passed backend, frontend and
PostgreSQL GitHub jobs at code head 5a7f093. This covers the current 167-case collection:
138 backend cases(the opt-in PG case runs in its own job) plus29 ML cases. The local
minute-boundary test failure below was fixed and CI passed; no current test failure
remains. Full browser 46passed, followed by final 4/4completion/research checks in
Chromium/Firefox(1.1 min), including disabled-provider synchronization. Configured
research manual launcher also passed loopback health. Dependency check passed.
Approved actual DB adoption preserved all20 original row hashes/counts, passed
integrity/schema check and recorded f7c9b3642d66 with 38 application tables. The local
disposable PostgreSQL cluster was stopped after acceptance. Follow-up documentation
records this approved execution; final merge still requires checks on its current head.

## Completion and provider extension acceptance — 4 December 2026

- Initial complete backend/ML gate: 159 passed,1 existing warning,388.15s, including
  isolated PostgreSQL18 migration preservation/concurrent idempotency/reservations.
- Extended complete local collection: 166 passed,1 failed of 167,370.68s. The auth
  fixed-window test crossed an actual minute boundary; it now freezes the consumed
  window explicitly.13 focused auth/provider/document checks passed after correction;
  final 25 focused auth/provider/backtest/research checks passed in 54.35s. No product
  limiter was loosened. Final GitHub checks execute backend, ML and isolated PG jobs.
- Full Chromium/Firefox:46/46 passed in 3.3 minutes. Final fixture-caption correction
  followed by a fresh production build and 2/2 completion journeys passing in 1.3 min.
  Further targeted completion/research checks cover the explicitly unconfigured
  news-sync path with all provider keys disabled by the browser helper.
- Build/type/lint pass; zero lint warnings. Ruff/format pass. Installed dependency
  consistency(pip check) passes. Next 16 warns React 18 support is deprecated; preserved
  the requested React18 stack rather than introducing a framework migration.
- All six new Chromium 390px report/profile/Lab captures opened and inspected in
  light/dark themes; functional widths 390/768/1440 in both browsers. Automated axe
  scope includes reports/profile/Lab both themes and existing overview checks.
  Fixed select names, keyboard scroll region, contrast and fixture provenance copy.
- Actual Groq model/schema/source-selection calls pass. All six Indian companies
  have mapped recent Marketaux articles;3 actual Infosys records/classifications
  persisted and replayed without extra rows in a disposable DB. FMP 72 Indian 402s
  are documented provider restrictions, not ignored successful tests.
- Frozen FinBERT 300 human-label evaluation: balanced accuracy 0.753333, macro F1
  0.754897, log loss 0.690745. Full pinned safetensors SHA256 verified. Detailed
  sampling/confusion matrix/limits are in FINBERT_EVALUATION.md.
- LR/RF/XGBoost/LightGBM plus baselines ran at 1/5/20 horizons, with 3 purged expanding
  folds per candidate. This execution used explicit synthetic fixtures only.
- Read-only source backup/clone rehearsal passed integrity, all original row hashes
  and Alembic schema equality. A later read-only check confirmed the existing source
  still has identical rows and no Alembic revision. No user DB was reset/stamped.
- Manual launcher: proxied health/report HTTP200, loopback-only listeners, Ctrl+C
  cleanup verified ports 3100/8011 closed. Scheduler default plan runs without opening
  app data. Existing DB scheduler execution awaits explicit migration approval.

Earlier entries are historical evidence, not current counts or unresolved backlog.

Baseline captured on 3 December 2026 at a7aaf5f before application code changes.

| Command | Executed result |
| --- | --- |
| backend/.venv/Scripts/python -m pytest -q (backend cwd) | 62 passed, 1 Starlette/httpx deprecation warning, 118.95s |
| backend/.venv/Scripts/python -m pytest ml/tests -q | 2 passed |
| npm run type-check (frontend cwd) | PASS |
| npm run lint | 0 errors, 17 pre-existing hook/effect warnings |
| npm run build | PASS, 16 generated pages, Next.js React 18 deprecation warning |
| python -m ruff check backend/app backend/scripts ml/src ml/tests | PASS |
| python -m ruff format --check backend/app backend/scripts ml/src ml/tests | PASS, 84 files |

## Browser baseline
Playwright Chromium captured overview, stock directory and protected portfolio/lab
entry on a separate production preview at port 3001. Existing dev server on 3000
returned 500 with missing Next modules; those captures were rejected. Source builds
successfully; restart the stale dev process before judging the application broken.
The preview API origin did not provide usable market data in the captures. Accepted
images are local, ignored evidence in docs/implementation/evidence/. Screenshots
were opened and inspected. Logged-out portfolio and lab redirect to login; this
checks the guard, not authenticated functionality. No user database was mutated.

## Phase gates
Every phase runs plan - implementation - focused unit tests - API/persistence tests
? browser interactions - visual inspection - regressions - security/performance
review - corrections - documented status. Never mark a gate passed without evidence.

Financial tests must cover deterministic arithmetic, fees, partial liquidation,
zero/negative/non-finite inputs, missing prices, timestamp alignment and reconciliation.
Use independent expected results rather than assertions that repeat implementation.
Provider tests stub explicitly labelled data and exercise timeout/failure/freshness.
Persistence tests use isolated temporary SQLite databases; PostgreSQL locking and
migration checks require an isolated PostgreSQL service before claiming support.

Frontend Playwright tests should check keyboard search, result selection, aborting
stale requests, error/retry, responsive navigation, theme persistence, account menu
and existing routes at 390, 768 and 1440px. Exercise both themes; inspect screenshots.
Use axe for automated accessibility signals; manually verify focus and contrast.
Never interpret automated checks alone as complete accessibility certification.

CI already runs backend, ML, Ruff, Alembic and frontend checks. Add browser coverage
with deterministic labelled network fixtures; separate live-provider acceptance from
stable CI. Never use production data, send real email or execute financial orders.

## Phase 1 browser harness
Run npm run build, then npm run test:e2e from frontend/. The suite starts a production
Next server on 3100 and backend/scripts/browser_test_server.py on 8011. The Python
server creates a fresh temporary SQLite database, random signing key and explicit
benchmark-fixture provider before importing settings. SMTP and LLM calls are disabled.
No development/production database is selected. Windows defaults to backend/.venv;
set SMARTSTOCK_TEST_PYTHON when the test interpreter lives elsewhere.

The interaction suite intercepts explicitly labelled simulated fixtures. The separate
integration spec forwards browser requests to the disposable real FastAPI backend,
registers a unique user, saves onboarding after failure/retry, researches TATASTEEL,
buys and sells two simulated shares and verifies wallet/holdings/ledger reconciliation.
This verifies actual frontend/backend integration without a live financial feed.

Chromium runs all overview axe rules (WCAG 2 A/AA and 2.1 AA) in both themes at three
widths. Firefox 159 on this Windows host crashes during axe evaluation, in both
partial and legacy modes, while its functional tests pass. Axe is therefore scoped
to Chromium; Firefox still runs all functional, theme, layout and screenshot checks.
This limitation is explicit and is not a claim of Firefox accessibility compliance.

## Phase 2 acceptance follow-up — 4 December 2026
The integration spec now uses the actual Next proxy without broad interception.
Only the explicit onboarding failure is intercepted. Chromium and Firefox both
passed registration, onboarding retry, research, watchlist create/save/reload/
rename/remove/delete/cancel and simulated buy/sell/order/ledger reconciliation.
Order bodies are independently retrieved from the persisted orders endpoint;
Chromium CDP response-body retrieval stalled after removing the onboarding route,
although the application received the response and completed the order.

Backend regression run: 79 passed, one existing Starlette/httpx warning. Subsequent
focused cache/Yahoo/stream run: 14 passed. Migration test uses a temporary SQLite
file and runs upgrade to pre-watchlist revision, upgrade head, downgrade and upgrade
again with a preserved sentinel. This is SQLite evidence, not PostgreSQL acceptance.
Production build and type-check passed; lint: 0 errors, 14 existing warnings.
Full browser regression rerun: 28 passed (Chromium + Firefox, 1.4 minutes).

## Phase 3 research acceptance — 4 December 2026
Ten ML tests passed, including hand-computed Bollinger/ATR/VWAP, flat RSI, warmup
and invalid-period checks. Focused research/provider regression: 19 passed. Full
backend regression: 87 passed, one existing warning; subsequent expanded Upstox
contracts: 12 passed. Build/type-check/Ruff passed; lint 0 errors, 14 warnings.
Full browser suite: 32 passed. Subsequent stricter research captures/alignment test:
2 passed (Chromium/Firefox), six viewport/theme captures per browser. Opened and
inspected all six Chromium research screenshots at 390/768/1440px light/dark.
Hidden Recharts tooltip overflow after resizing was reproduced in both browsers,
fixed by chart containment and reverified with document-width assertions.
These are labelled one-bar visual fixtures, not evidence of financial data coverage
or complete Phase 3 acceptance. Existing Firefox axe limitation still applies.

Final backend run after expanded provider contracts: **93 passed**, one existing
Starlette/httpx deprecation warning (157.06s). Shared ML suite after statement
normalization: **20 passed**. Statement tests cover decimal scale, independent
margins/ROE/growth, incompatible periods/scopes/currencies, immutable records,
publication cutoffs, future restatements and conflicting equal-time revisions.

## Financial/session integrity acceptance — 4 December 2026
100 backend tests passed (one existing Starlette/httpx warning), 20 ML tests passed;
38 Chromium/Firefox browser tests passed. New checks cover atomic concurrent order
replay/user isolation/conflicts/failure retry, exact paise valuation, unavailable
wallet/quotes, shared atomic auth counters, forwarded-IP spoof rejection and
reset/logout/refresh access revocation. Real proxy browser journey replays a filled
buy after selling and verifies unchanged cash/holdings. UI tests check ambiguity
retry keys and wallet/holdings error states. CSV quoted/formula-like cells tested.
Two additive-table migrations round-trip on disposable SQLite; sentinel preserved.
Build/type-check/Ruff pass; lint 0 errors/14 warnings. Small final model-default and
client preflight corrections additionally passed 11 focused financial/auth tests.
PostgreSQL concurrency is not verified. No development DB migration/reset occurred.

Strategy lab follow-up: 13 backend lab/provider tests and 21 ML tests passed.
Four Chromium/Firefox research/account responsive cases passed, followed by both
Lab adjustment opt-in cases (including 390/768/1440px in both themes). All six
Chromium Lab captures were opened and inspected. Initial opt-in test had an
ambiguous alert selector due to Next's route announcer; scoped it to main and both
browsers passed. Production build/type-check/Ruff/format passed. Existing warnings
remain. This targeted evidence follows the prior 100-backend/38-browser regression;
it is not a claim of a new complete 102-backend/40-browser run.

## User-directed Phase 3–7 batch gate
No Playwright was run. CI browser steps now require explicit workflow_dispatch
run_browser=true instead of running automatically on PRs. Coding through Phase 7
preceded the next broad checks, as requested by the user.
- Combined backend/ML: 133 passed, one existing Starlette/httpx warning, 266.35s.
  Command from backend: `python -m pytest tests ../ml/tests --import-mode=importlib -q`.
- Final edge-case corrections and one added risk test: 12 focused tests passed,
  35.89s, covering imports, ownership, alert races, risk, synthetic model training,
  sentiment evaluation and migration round-trip/schema alignment.
- Production build and TypeScript passed; lint 0 errors/14 existing warnings;
  Ruff and formatting passed (120 files in checked scope).
- Synthetic training executed LR, RF, XGBoost and both baselines at 1/5/20 horizons;
  manifest serialization/fixture-serving rejection and temporal purging verified.
  These results establish pipeline behavior, never real predictive performance.
- Migration check initially flagged the deliberately unmanaged preservation sentinel;
  the test now removes only its own disposable sentinel after verifying preservation,
  then runs Alembic schema check successfully. No user DB migration/reset occurred.
- A combined-run module basename collision was resolved using importlib collection;
  root pytest settings now preserve this mode and explicit async fixture scope.
No claim of a new full 134-test run is made after the final added test. UI browser/
visual acceptance and live provider/model/SMTP acceptance remain unverified.

## Resumed browser gate - 4 December 2026
The user explicitly re-enabled Playwright. The new real-proxy workspace journey
tests imports/fixture visibility, exact statement normalization, saved screens,
comparison, alerts/preferences and truthful empty risk against disposable SQLite.
All model/artifact paths, AI and SMTP are disabled in the browser server. Older
authenticated research mocks now use actual response envelopes. Six Chromium mobile
captures in both themes were visually inspected; layouts also assert 768/1440px.
Backend/ML: 132 passed in the combined run; two sandbox temporary-directory setup
errors. All 5 tests in the affected migration/model files passed with full access,
covering the complete 134-test collection across these runs. Build/type/Ruff pass;
lint 0 errors/14 existing warnings. Real feed/model/SMTP/PostgreSQL remain unverified.
Complete resumed browser run: 42/42 passed in Chromium and Firefox (2.2 minutes).

## Phase 8 gate
Combined backend/ML: 147 passed, one existing Starlette/httpx warning, 346.25s.
New cases independently check fee HALF_UP/large integers, frozen fees/idempotent
replays, exact liquidation, reserved cash/shares, competing placements, concurrent
fill/cancel, ownership, source age/identity failure and snapshot atomicity. Real
Alembic round trip/schema comparison preserves the disposable sentinel. No existing
development DB was migrated or reset; PostgreSQL is still not verified.
Playwright: 44/44 Chromium/Firefox passed. Final Wallet reservation display and
expected-error logging corrections followed by fresh build and 4/4 targeted real
proxy journeys in both browsers (39.1s). This is a full run followed by focused
correction verification, not another complete 44-test rerun. Build/type/Ruff/format
pass; lint 0 errors/14 existing warnings. Both mobile order-book themes inspected.
Final shared-lock admin compatibility correction: 2 focused checks passed, preserving
missing-wallet 404 and verifying reservation/admin plus legacy concurrent-market paths.
