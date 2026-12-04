# Component inventory

Source audit: 4 December 2026. This document describes the current implementation
and the proposed redesign. Proposed components are not delivered application code.
Rendered screenshot evidence and acceptance belong in [VISUAL_QA.md](VISUAL_QA.md).

## Existing foundations

The application uses Next.js 16.5 App Router, React 18, TypeScript, Tailwind 3,
next-themes, Lucide SVG icons and Recharts. Keep these dependencies and all API
contracts. `frontend/app/globals.css` provides semantic CSS variables; Tailwind
maps them to `surface`, `txt`, `brand`, `financial` and `ai` utilities.

Source inspection found green brand values and hardcoded forest-green sidebar and
account surfaces, violet AI treatments, arbitrary allocation colors, 9–11px labels,
heavy font weights, 16px surface radii and inconsistent inline control classes.
These are source findings, not measured contrast or rendered-layout failures.

| Existing component | Source | Current responsibility | Planned treatment |
| --- | --- | --- | --- |
| Root layout | `frontend/app/layout.tsx` | Theme/auth providers, shell, assistant, skip link | Retain provider order and accessible entry; no API changes |
| AppShell | `frontend/components/layout/AppShell.tsx` | Desktop sidebar, mobile dialog, main container, header/footer | Shared responsive shell, calm surfaces and consistent content gutters |
| Sidebar | `frontend/components/layout/Sidebar.tsx` | Grouped routes, active state, admin visibility, promotional footer | User-goal navigation, compact identity, remove marketing callout from task workspace |
| Header | `frontend/components/layout/Header.tsx` | Global search, theme toggle, account menu, route text | Human route names, useful context only, keyboard-safe account menu |
| Footer | `frontend/components/layout/Footer.tsx` | Research and virtual-trading disclaimer | Compact, accurate educational/source limitations |
| ThemeProvider / ThemeToggle | `frontend/components/theme/` | Persistent light/dark selection | Slate & Cobalt/graphite semantic themes; same identity in both modes |
| ProtectedRoute | `frontend/components/auth/ProtectedRoute.tsx` | Authenticated-page entry | Preserve authentication behavior and destination semantics |
| DataState | `frontend/components/ui/DataState.tsx` | Shared loading, unavailable/empty status and retry | Distinguish skeleton, empty, unavailable, stale, error and actionable retry |
| StockSearch | `frontend/components/market/StockSearch.tsx` | Debounced provider search, combobox keyboard controls, global shortcut | Reuse behavior; align density and selected-result states |
| MarketIndicesBar | `frontend/components/market/MarketIndicesBar.tsx` | Validated source index quotes and timestamps | Compact market strip, retain source/freshness and unavailable states |
| DiscoveryOverview | `frontend/components/market/DiscoveryOverview.tsx` | Tracked gainers/losers, sample breadth and coverage disclosure | Compact tables; keep tracked-sample scope explicit |
| OverviewWorkspace exports | `frontend/components/market/OverviewWorkspace.tsx` | Source-backed price chart, owned virtual cash, research shortcuts | Recompose overview around actual account/market tasks; keep accessible chart inspection |
| PreferredWorkspace | `frontend/components/market/PreferredWorkspace.tsx` | Saved user workspace destination | Subtle contextual link, retain preference behavior |
| FinancialChart | `frontend/components/market/FinancialChart.tsx` | Price periods, source history, RSI/MACD and technical metadata | Stable chart frame, readable axes, coherent controls and text alternatives |
| TechnicalSignalCard | `frontend/components/market/TechnicalSignalCard.tsx` | Rule-based technical signal and illustrative scenarios | Remove glow/Sparkles presentation; label as technical rules, never a trained forecast |
| ResearchWorkspace | `frontend/components/market/ResearchWorkspace.tsx` | Owned statements, shareholding, trained-model availability, news, peers, advanced source import | Contextual research tabs; preserve scope, fixtures, sources, publication dates and advanced import |
| WatchlistPicker | `frontend/components/market/WatchlistPicker.tsx` | Save an identified instrument to an owned watchlist | Compact contextual action, preserve venue identity and ownership |
| MarketNewsFeed | `frontend/components/market/MarketNewsFeed.tsx` | Sourced financial articles and empty/failure states | Editorial list with publisher/time/source; no invented summaries or sentiment |
| PortfolioRisk | `frontend/components/market/PortfolioRisk.tsx` | Current-weight historical risk scenario and correlations | Separate risk destination within portfolio; retain methodology and unavailable metrics |
| ObservedPerformance | `frontend/components/market/ObservedPerformance.tsx` | Actual saved equity observations and external-flow-adjusted metrics | Keep distinct from historical risk/backtest charts |
| TradeModal | `frontend/components/trading/TradeModal.tsx` | Virtual buy/sell validation, confirmation, fees and retry | Accessible review/confirm dialog with persistent virtual-trade label and execution/source details |
| VirtualOrderBook | `frontend/components/trading/VirtualOrderBook.tsx` | Pending orders, cancellation, fills and equity observations | Purposeful order tabs and compact tables; no change to execution behavior |
| LegacyHoldingIdentity | `frontend/components/trading/LegacyHoldingIdentity.tsx` | Explicit venue/instrument confirmation | Keep the confirmation workflow; never silently assign ambiguous holdings |
| PaperReset | `frontend/components/trading/PaperReset.tsx` | Explicit preserved-history account reset | Separate destructive action with existing safeguards |
| StrategyLibrary | `frontend/components/trading/StrategyLibrary.tsx` | Saved strategy editing, import/export, selection and reuse | Library beside setup; preserve versioned strategy definitions |
| ResearchPreferences | `frontend/components/market/ResearchPreferences.tsx` | Home destination, news sort, statement scope, model horizon | Settings subsection with save/retry feedback |
| StockAssistant | `frontend/components/assistant/StockAssistant.tsx` | Existing grounded research assistant | Quiet, optional entry; retain its factual and availability boundaries |

## Planned shared primitives

Extract these only where multiple redesigned screens actually need them. Avoid a
second component library or generic wrappers around every section.

| Planned primitive | Intended contract and states |
| --- | --- |
| PageHeader | One page title, concise purpose, optional primary action and source/as-of context |
| Button / IconButton | Primary, secondary and quiet variants; hover, focus, disabled and in-progress states; accessible names |
| Field / Input / Select / Textarea | Persistent labels, descriptions, required/error associations; 40px normal controls, 44px touch targets where needed |
| Tabs / SegmentedControl | Keyboard navigation, selected state, logical heading structure and explicit panel relationship |
| FinancialValue / Movement | Shared INR/percentage/precision formatting; tabular numerals; signed movement text plus icon, not color alone |
| SourceStatus | Source, timestamp, scope and stale/unavailable/fixture distinction; transport health does not prove fresh prices |
| DataTable | Semantic headers, right-aligned numbers, consistent row density, keyboard-accessible horizontal scroll region |
| Dialog | Focus trapping/restoration, labelled title/description, escape/cancel rules, clear pending and error feedback |
| EmptyState / Skeleton / InlineNotice | Differentiate no records from retrieval failure, preserve useful existing data during background work |
| ChartFrame | Stable height, readable controls/legend, source and methodology footer, keyboard/text alternative |

## Reuse and consolidation priorities

1. Consolidate repeated input/button/table class strings across settings, alerts,
   reports, saved strategies and research imports, while preserving handlers.
2. Keep `StockSearch` as the single combobox implementation. The existing shortcut
   focuses stock search; it is not a general command palette.
3. Standardize values currently formatted through `.toFixed`, local `money()`
   helpers and `Intl.NumberFormat`. Keep integer-paise accounting in the backend.
4. Replace hardcoded chart/AI colors with a small semantic categorical palette;
   financial green/red remain meaningful rather than decorative allocation colors.
5. Reuse source-aware states; avoid replacing missing data with polished fake charts.

## Preservation and verification contracts

- Retain accessible search names, navigation semantics, native-dialog behavior,
  protected/admin-only entry and the existing order idempotency/retry flow.
- Preserve progressive Markets loading, shared state, persistent cache, viewport
  subscriptions, scroll restoration and connection/freshness disclosures.
- Preserve all source-rights/fixture controls and the distinction between heuristic
  signals, evaluated predictions and grounded assistant explanations.
- Relevant browser suites: `frontend/e2e/workspace.spec.ts`,
  `overview-design.spec.ts`, `market-performance.spec.ts`,
  `research-workspace.spec.ts`, `virtual-trading.spec.ts`, `completion.spec.ts`
  and `integration.spec.ts`. Existing tests document contracts, not proof that the
  proposed redesign has passed them.
