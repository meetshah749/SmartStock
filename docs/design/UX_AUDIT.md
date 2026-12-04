# SmartStock visual and interaction audit

Audited 4 December 2026 against the running production build and repository source.
The browser harness used disposable SQLite, a fictional audit account and explicitly
labelled benchmark fixtures. No user portfolio or actual provider data was captured.
This record identifies current defects and planned fixes; it does not mark proposed
redesigns as implemented.

## Evidence

41 Playwright screenshots cover13 authenticated routes in both themes, Overview
and Markets additionally at1024/768/390px, and login/registration/recovery in light.
No shell horizontal overflow or browser `pageerror` occurred in that capture. This
does not establish accessibility, data correctness or all interaction paths. The
capture manifest is `.superdesign/tmp/before/audit.json`; selected screenshots are
preserved below in `screenshots/before/`.

| Finding | Actual evidence / source | Priority and planned change |
| --- | --- | --- |
| Overview answers market research before personal account status | `overview-light-1440.png`; `app/page.tsx`, `OverviewWorkspace.tsx` | High: lead with an account summary when authenticated; keep sourced market history separate from account returns |
| Green brand is visually indistinguishable from financial gains | Overview and Markets screenshots; hardcoded `#10251e`, `#153b2b`, `#c4ed9f` | High: Slate/Cobalt interactions, neutral portfolio summary, green/red only for financial meaning |
| Labels and source disclosures are difficult to read | Many10–11px labels on the chart, Markets cards, news and forms | High:12–13px minimum ordinary secondary text; shorten labels rather than shrinking them |
| Mobile overview is an extended stack of desktop panels | `overview-dark-390.png`, roughly4,000px tall | High: account/market essentials first, compact index strip and contextual disclosure; fewer repeated search/task panels |
| Research begins with two search fields, descriptive badges and another filter field | `stocks-light-1440.png` | High: one directory toolbar, clear full-dataset filter vs global search purpose, compact rows with freshness column |
| Market sample information is buried on Overview rather than supporting Markets | `DiscoveryOverview.tsx`, `app/stocks/page.tsx` | High: compose existing tracked gainers/losers/breadth/sector data into Markets without representing it as exchange-wide coverage |
| Portfolio repeats four equal KPI cards and large empty boxes | `portfolio-light-1440.png`, `app/portfolio/page.tsx` | High: one value-led summary row and meaningful holdings empty state; no empty allocation chart container |
| Risk, observed performance and virtual orders form one very long page | Portfolio screenshot; `PortfolioRisk`, `ObservedPerformance`, `VirtualOrderBook` | High: labelled local sections/tabs; preserve scenario/account-performance distinctions and all order safeguards |
| Navigation groups expose implementation tools rather than tasks | `Sidebar.tsx`, `lib/navigation.ts`; persistent marketing box | High: goal-based General/Investments/Research/Account grouping; contextual advanced tools; remove promotional block |
| Breadcrumbs expose route names such as Stocks and Backtesting | Markets and Strategy Lab screenshots; `Header.tsx` | Medium: explicit human-readable route map; breadcrumbs only for nested research, not duplicated page titles |
| Strategy library dominates the screen before strategy setup | `backtesting-light-1440.png` | High: guided setup → rules → assumptions → run → results; keep saved strategies in a secondary pane/disclosure |
| Several visual systems coexist |16px panels,6px small cards, large rounded buttons, violet icons, dense uppercase text | High: semantic tokens and shared controls; remove hardcoded page colors without altering financial semantics |
| Authentication feels like an application panel with full navigation | `login-light-1440.png`; login/register source | Medium: minimal public shell, contained accessible form, recovery links; preserve authentication and consent contracts |
| Important model concepts can be confused | `TechnicalSignalCard.tsx` vs evaluated `/research/.../prediction` section | High: separate technical-rule scores from evaluated-model insights; show real unavailability rather than illustrative confidence |
| Source code contains decorative shadows/blurs even where screenshots look restrained | login/register `shadow-2xl`, blurred circles; portfolio KPI shadows | Medium: eliminate decorative effects; use fine borders and meaningful overlay elevation |
| The assistant launcher overlaps chart/reading space on mobile | `overview-dark-390.png` | Medium: reserve a safe position or use contextual access; maintain the existing grounded assistant behavior |

## Existing strengths to preserve

The application already has working global stock search with keyboard controls,
responsive modal mobile navigation, theme persistence, source-labelled histories,
unavailable-data states, owned research/report/strategy workflows and virtual-order
safeguards. Markets now loads progressively and preserves cached records through
outages. The redesign should improve their presentation rather than replace them.

## Implementation order

1. Audit and route/component inventory, then concrete canvas review.
2. Semantic tokens and shared type/controls, with light/dark contrast verification.
3. App shell, goal-based navigation and public/auth layout.
4. Overview and Markets; preserve existing query, cache and subscription modules.
5. Stock research and evaluated-model presentation.
6. Portfolio, contextual risk and virtual trading.
7. Strategy Lab and editorial research/news surfaces using existing sources.
8. Authentication/onboarding/settings polish and full visual regression review.

The detailed preservation map is in [PAGE_SPECIFICATIONS.md](PAGE_SPECIFICATIONS.md)
and [COMPONENT_INVENTORY.md](COMPONENT_INVENTORY.md). Proposed navigation must not
create routes or datasets that do not exist.
