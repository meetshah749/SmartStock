# Overview redesign acceptance — 4 December 2026

The overview now has a responsive market workspace: source-backed price history,
instrument/timeframe controls, keyboard observation inspection, index cards, owned
virtual cash, company search, research shortcuts, discovery and authorized news.
Shared navigation, header, surfaces, spacing, controls and light/dark colors extend
the visual system across existing routes. Data provenance and unavailable states
remain explicit; no fictional prices, returns or balances were added.

Visual inspiration: [Capitol on Dribbble](https://dribbble.com/shots/27437128-Capitol-Investment-Dashboard-UI-Design).
The implementation uses original application components; no reference assets copied.

## Executed checks

- Final full Playwright run: 50 passed in 3.9 minutes, Chromium and Firefox.
- Light/dark responsive captures inspected at 1440, 768 and 390 pixels.
- Chromium axe WCAG checks passed at each theme/viewport combination.
- Source chart interaction, stale-data removal on provider failure and actual owned
  fixture-wallet balance verified. Fixtures are marked as development data.
- Production acceptance build, TypeScript check and lint passed (zero lint warnings).
- Ruff check and formatting passed for the optional browser-server port argument.

Acceptance builds use `.next-acceptance`; optional test ports isolate acceptance
from the user's running frontend/backend on 3100/8011. No existing database rows,
schemas, provider settings or credentials were changed by this redesign.

## Local preview

The original manual workspace remains on http://127.0.0.1:3100. Keep its supervisor
running to preserve temporary accounts/trades. Automatic approval review rejected
starting the redesigned production preview on port 3101 with “blocked by policy”;
the review supplied no further reason. The built preview can be started manually
in a separate PowerShell terminal, preserving the existing backend:

```powershell
cd D:\SmartStock\frontend
$env:SMARTSTOCK_ACCEPTANCE_BUILD='1'
$env:BACKEND_API_URL='http://127.0.0.1:8011'
node node_modules/next/dist/bin/next start --hostname 127.0.0.1 --port 3101
```

Open http://127.0.0.1:3101 after startup. This uses the same temporary backend as the
original workspace. Existing external data blockers in KNOWN_LIMITATIONS.md remain.
