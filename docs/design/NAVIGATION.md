# Navigation and information architecture

Source audit: 4 December 2026. The mapping below is a proposed Slate & Cobalt
redesign, not an implemented route migration. Retain existing URL contracts,
protected-route behavior and admin authorization. Do not create dead navigation
entries for services or datasets that do not exist.

## Current structure and problems

`frontend/lib/navigation.ts` currently exposes Workspace (Overview, Markets,
Watchlists, Screener, Alerts, Reports, Compare stocks), Portfolio (My portfolio,
Paper wallet), Quant Lab (Backtesting), and Account (Profile & settings,
Investment profile). Administration is conditionally visible to admins.

The categories mix tools with goals; the seven-item Workspace group competes with
other groups. Portfolio workflows are split between holdings, order actions and
cash ledger without an explicit Paper Trading destination. Research is distributed
across stock detail, screener, reports and homepage news. Header context derives a
raw pathname (`stocks`, `backtesting`) instead of human route names. A sidebar
marketing callout consumes persistent task space.

## Proposed primary navigation

| Group | User-facing destination | Existing URL / context | Behavior |
| --- | --- | --- | --- |
| General | Overview | `/` | Actual account and market summary; source-aware research shortcuts |
| General | Markets | `/stocks` | Market sample context and progressive company directory |
| General | Watchlist | `/watchlists` | Owned named watchlists; keep create/rename/delete and venue identity |
| General | Discover | `/screener` | Full screener with saved filters; comparison remains contextual |
| Investments | Portfolio | `/portfolio` | Holdings, owned balances, account observations and allocation |
| Investments | Paper Trading | `/portfolio` order-book context, with `/wallet` cash-ledger link | Existing virtual trades, pending orders and confirmation workflow |
| Research | Strategy Lab | `/backtesting` | Existing strategy setup, runs, results, library and exports |
| Research | News & Research | `/reports`, with contextual stock news link | Saved private reports remain the real destination; do not imply an exchange-wide news route |
| Account | Notifications | `/alerts` | Existing alert rules, inbox, delivery preferences and manual evaluation |
| Account | Settings | `/profile` | Profile, research defaults and recorded consent; appearance via existing theme control |

Do not place two indistinguishable `/portfolio` links in the sidebar until the
screen has stable, accessible local sections or tabs. The first implementation can
keep **Portfolio** as the primary destination and expose **Paper Trading**,
**Cash ledger** and **Risk Analysis** contextually inside it. This preserves clear
active-state behavior without inventing new backend services.

Likewise, keep the truthful sidebar label **Reports** until an existing news view
is actually composed into a combined News & Research experience. A proposed name
must not promise functionality the current route cannot deliver.

## Contextual navigation

| Requested concept | Existing location | Planned navigation treatment |
| --- | --- | --- |
| Risk Analysis | `PortfolioRisk` within `/portfolio` | Portfolio local tab/section, with its historical current-weight scenario label |
| AI Insights | Evaluated-model section of `ResearchWorkspace` within `/stocks/[symbol]` | Stock research tab; retain unavailable-model state and symbol/horizon context |
| Technical indicators | `FinancialChart`, `TechnicalSignalCard` on stock detail | Technicals tab; clearly distinguish rules from trained models |
| Comparisons | `/compare` and screener common-metric comparison | Contextual Compare action from stock/Discover, retaining the direct route |
| News | Homepage `MarketNewsFeed` and owned stock articles | Editorial stock News tab and overview preview; sources remain attached |
| Research imports | `ResearchWorkspace` advanced `<details>` | Advanced contextual disclosure, not a primary sidebar item |
| Cash ledger | `/wallet` | Link from Paper Trading/Portfolio and account menu |
| Investment profile | `/onboarding` | Keep registration continuation and a Settings link |
| Account administration | `/admin` | Admin-only account menu/group; keep direct route authorization |

No dedicated `/risk`, `/ai`, `/news`, `/paper-trading` or `/settings` route exists at
audit time. UI-local tabs/anchors can improve access without changing API contracts;
do not link to invented paths. If new frontend aliases are later justified, preserve
all existing destinations and test deep links explicitly.

## Account and authentication map

| Route | Purpose | Required access and return path |
| --- | --- | --- |
| `/login` | Existing sign-in | Public; retain recovery and registration links |
| `/register` | Account creation and three consent acknowledgements | Public; retain continuation to `/onboarding` |
| `/forgot-password` | Recovery request | Public; retain anti-enumeration/backend response semantics |
| `/reset-password` | Token-based password reset | Public token flow; preserve URL-token handling and validation |
| `/verify-email` | Email verification and resend | Account-aware; accurate SMTP/development availability |
| `/onboarding` | Experience, goals and risk preference setup | Protected; save failure/retry must remain visible |
| `/profile` | Existing profile/preferences/consent | Protected; no invented MFA, account deletion or privacy export controls |
| `/admin` | User/system/order administration | Admin-only; never a normal investor navigation item |

## Shell and interaction rules

- Desktop: calm sidebar and compact header; a neutral shell with cobalt selected
  states. Remove decorative promotion from the navigation column.
- Tablet: allow a smaller rail only if labels remain discoverable and keyboard
  accessible. An explicit menu button is preferable to unexplained icons.
- Mobile: retain the existing native navigation dialog, focus return and clear
  close control. All real destinations remain accessible without horizontal shell
  overflow; long tables scroll within labelled regions.
- Keep global stock search and its existing keyboard shortcut. A general command
  palette is optional future UI work, not an implemented capability.
- Preserve `aria-current="page"` for routes; use proper tab selection semantics
  for within-page views. Do not mark several sidebar items active for one URL.
- Show breadcrumbs only when they provide context (for example, Markets → TCS).
  Do not repeat “Workspace /” above every page without a meaningful parent link.

## Acceptance checks for implementation

Verify every current route remains reachable, admin links stay restricted,
authenticated destinations preserve login behavior, stock/venue deep links work,
mobile menus close and restore focus, keyboard search remains intact, and browser
back/forward retains appropriate page state. Update accessible-name selectors in
tests only when a deliberate user-facing rename changes the contract.
