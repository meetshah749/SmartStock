# Visual QA and staged acceptance

## Status

Stage1 repository/source audit and baseline screenshot capture are complete.
Slate & Cobalt tokens, navigation and page specifications are documented proposals.
Canvas design work is in progress. The running frontend still uses its existing
green identity; stages2–9 implementation must not be described as complete.

## Baseline environment and evidence

Playwright Chromium, production Next build, a1440×1000 base viewport, disposable
SQLite and benchmark-fixture provider. Source data is deliberately labelled
DEVELOPMENT DATA; the audit account is fictional. No production prices, account
information, credential or local user database entered screenshots.

Capture script: `.superdesign/tmp/capture-before.cjs`.
Full manifest/screenshots: `.superdesign/tmp/before/` (ignored working artifacts).
Selected durable evidence: `docs/design/screenshots/before/`.

| Coverage | Result |
| --- | --- |
|13 authenticated routes × light/dark ×1440px |26 screenshots captured |
|Overview/Markets ×1024/768/390px ×light/dark |12 screenshots captured |
|Login/register/forgot-password ×light ×1440px |3 screenshots captured |
|Observed horizontal shell overflow |0 of41 captures |
|Browser page exceptions during capture |0 |
|Frontend type check, lint, production build |Passed for the unchanged app baseline |
|Existing Overview/search/navigation/market outage journeys |16 passed across Chromium and Firefox |
|Full WCAG AA conformance |Not established by screenshot capture |
|New frontend behavior and regression acceptance |Not applicable yet: no redesign code applied |

Manually inspected representative Overview light desktop/dark mobile, Markets,
Portfolio, Strategy Lab and Login screenshots. Findings are in
[UX_AUDIT.md](UX_AUDIT.md). Clean overflow/console results do not resolve the
hierarchy, legibility and mobile composition defects observed visually.

## Required gates for implementation stages

For each affected stage: run `npm run type-check`, `npm run lint`, `npm run build`
and relevant existing Playwright journeys. Capture actual light/dark rendering at
1440/1024/768/390px; inspect financial tables, empty/loading/error/offline states,
dialog positioning, keyboard focus and mobile navigation. Add targeted checks only
for material new interactions. Preserve all API/source/auth/trading contracts.

Final acceptance must also cover the existing full browser suite. Record failures,
isolated retries and unavailable provider configurations explicitly; do not mark a
flaky or incomplete run as clean. Real evaluated-model, licensed-feed and provider
limitations remain product truth, not visual defects to hide.

## Review checklist

- A clear page purpose and primary action; no repeated generic KPI/card composition.
-12px+ essential labels,28–32px main financial values, tabular digits and consistent
  actual-currency formatting.
- Derived text inks where supplied palette colors fail ordinary-text contrast.
- Semantic headings, labelled inputs, visible focus, keyboard dialogs/tabs/search,
  accessible chart alternatives and reduced-motion behavior.
- No fake chart curves, forecasts, exchange-wide breadth, news or account returns.
- No app-shell overflow; deliberate independent overflow for wide financial tables.
- Stable quote row dimensions and preserved cached data during transient failures.
- Every original route/action remains reachable; proposed names do not promise
  unimplemented product capabilities.

## Stage progress

| Stage | State | Acceptance record |
| --- | --- | --- |
|1 Audit |Complete |41 baseline captures, source inventory, written UX findings |
|2 Design system |Specified, awaiting concrete canvas review |Semantic palette/type/spacing/contrast rules documented |
|3 App shell |Planned |Route-preserving navigation map documented |
|4 Overview/Markets |Canvas work |Use real existing data contracts; preserve Markets synchronization |
|5 Research/AI |Planned |Heuristic/evaluated-model distinction documented |
|6 Portfolio/Paper Trading |Planned |Scenario/observed-performance/order boundaries documented |
|7 Strategy/News |Planned |Source-aware editorial and guided workflow specifications |
|8 Auth/Settings |Planned |Existing authentication/consent/recovery preserved |
|9 Final QA |Not run for redesign |Requires implemented screens and full visual/functional evidence |
