# Phase 1 - UX foundation and design system

## Implemented
Graphite semantic tokens, grouped 216px sidebar, compact global search/header,
responsive native navigation drawer, three-task overview, shared data states and
accurate simulation/research footer. Existing routes are retained. Navigation links
point to implemented destinations; future notifications/watchlists are not fake buttons.

## Existing features improved
Search has debouncing, request cancellation, stale-response protection, response
validation, clear errors/retries and keyboard combobox selection. Indices/news stop
loading on failure and support retry. Directory browsing survives quote failure.
Account fields have associated labels. Onboarding checks save responses and supports
retry instead of redirecting on failure. Native order dialogs trap focus, support
Escape, lock background scrolling and restore the trigger after unmount.

## UI/UX improvements
Task-oriented research, portfolio and strategy entry; light/dark shared palette;
financial tabular numbers; compact SVG navigation; chart theme tokens; removal of
decorative gradient surfaces. Stock badges and chart controls wrap on mobile;
portfolio metrics use two columns at tablet widths. Missing RSI/MACD/SMA/history
are unavailable rather than fabricated. Quote status replaces universal delay claims.
The comparison heuristic is explicitly uncalibrated. Zero portfolio cash stays zero.

## Backend changes
No application endpoint, accounting algorithm, schema or existing database change.
Added scripts/browser_test_server.py to run real API acceptance against a fresh
temporary database, isolated signing key and explicitly selected benchmark fixtures.
SMTP and model providers are disabled in this harness.

## Testing
Baseline: 62 backend + 2 ML tests passed; type-check/build and Python style passed.
Current production build and strict TypeScript pass. Lint has 0 errors and 13 existing
warnings, down from 17. Added Playwright Chromium/Firefox CI with retained failure
artifacts. Final combined browser run: 28 passed (14 Chromium + 14 Firefox), 0 failed, 2.7 minutes.

Browser flows cover keyboard search, empty/error/invalid responses and retry, stale
requests, provider provenance, index/news failure, resilient directory, theme
persistence, native navigation and account menus, admin-link visibility, logout,
stock dialog Escape/focus restoration and responsive existing routes. Real API flow:
register -> onboarding failure/retry -> stock research -> buy two simulated shares
-> sell both -> wallet back to 50,000 paise -> empty holdings -> matching ledger.
Overview captures cover 390/768/1440px and both themes. Research, comparison,
portfolio, wallet, backtesting and profile also receive 390/768px layout checks.

## Problems discovered
Fixed blue-button contrast, dialog focus restoration, mobile wrapping, silent
onboarding failures, fabricated frontend technical indicators, incorrect delay labels
and the zero-cash portfolio fallback. Firefox's axe evaluation crashes on Windows
with both available runner modes; all axe rules remain enabled in Chromium while
Firefox runs the functional/theme/layout checks. No Firefox accessibility compliance
claim is made. Earlier failing runs are superseded only by executed successful runs.

## Pending issues
Notifications/preferences and saved features arrive with their backend phases.
The backend missing-quote portfolio valuation, approximate exchange calendar,
order idempotency, auth throttling/access-token revocation and evaluated prediction
pipeline remain pending as documented in FEATURE_AUDIT.md. Live feeds, SMTP,
PostgreSQL concurrency and complete accessibility certification are unverified.
Specialized research, portfolio and lab feature work is scheduled in later phases.
This foundation is not delivery of the entire modernization brief.

## Files changed
Root layout/global tokens; shared AppShell/Sidebar/Header/Footer; navigation and
market client; search/indices/news/chart/shared states; account/onboarding and
stock/portfolio views; native TradeModal; e2e suites/Playwright config; browser test
server; package manifests; CI; Superdesign resume state and implementation docs.

## Final status
PASS for the delivered shared UX foundation and executed acceptance checks. Full product remains incomplete; phases 2-11 are pending.
