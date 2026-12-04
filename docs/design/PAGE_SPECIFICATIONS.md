# Page specifications

Source audit and redesign plan: 4 December 2026. These specifications describe
existing behavior and the proposed user-centred composition. They do not certify
that redesigned application screens are implemented or verified. Preserve backend,
financial calculations, trained-model policy, source rights and API contracts.

## Overview — `/`

**Question:** What should I review or do next?

Current source: `frontend/app/page.tsx`, `OverviewWorkspace`,
`PreferredWorkspace`, `MarketIndicesBar`, `DiscoveryOverview`, `MarketNewsFeed`.
The page currently leads with indices and an individual-stock market chart, with
owned virtual cash, research search, task cards and news/discovery below.

Planned hierarchy: concise welcoming heading; verified account value/cash context
when signed in; useful market context; a limited watchlist/research continuation;
important sourced news and clear next actions. Retain signed-out entry without
inventing an account balance. An individual stock's historical chart must be
labelled as that instrument, not portfolio performance. Only show account-return
charts if actual saved observations and the existing performance contract support
them. Avoid four equal KPI cards and repeated promotional task containers.

Primary action: continue research / open relevant workspace. Secondary actions:
search stock, open portfolio, create a strategy. Keep provider and user-data
unavailability separate.

## Markets — `/stocks`

**Question:** What is moving, and which company should I inspect?

Current source: `frontend/app/stocks/page.tsx`, `market-store.ts`,
`market-cache.ts`, `MarketIndicesBar`. The directory is cursor-paginated in
approximately ten-record batches, with prefetching, persistent structured cache,
viewport-based quote interests, synchronization status and scroll preservation.

Planned composition: compact date/source strip, indices, disclosed tracked-market
gainers/losers and breadth when available, then a legible company table with search,
exchange and metadata sorting controls. Keep all existing progressive data behavior
when switching card presentation to rows. Do not render or fetch the whole directory
to make a polished mockup. Preserve full-directory search/sorting semantics.

`/market/overview` is a disclosed eight-stock research sample. Sector averages are
not licensed sector indices; tracked movers/breadth are not exchange-wide rankings.
Unavailable feeds get a calm explanation, not fabricated charts or numbers.

States: cache-first, initial skeleton, stale quote, reconnecting, offline, paused,
verified closed/unknown market, no filter matches and provider unavailable. Source
timestamps remain distinct from transport connection health.

## Watchlist — `/watchlists`

**Question:** What am I following and why?

Current source: `frontend/app/watchlists/page.tsx`, `WatchlistPicker`,
`frontend/lib/watchlists.ts`. Owned named lists support create, rename, confirmed
delete, membership removal, text filtering and symbol/company sorting.

Planned composition: list selector with compact management actions; a clear empty
state; company rows with venue identity and research entry. Saving still happens
from the real stock picker. Do not add fictional price-change alerts, notes or
streaming quotes that the membership contract does not supply. Preserve duplicate
membership and deletion safeguards.

## Discover — `/screener`

**Question:** Which available companies match my criteria?

Current source: `frontend/app/screener/page.tsx`. Existing bounded screening supports
market/technical/financial/sentiment filters, saved screens and common-metric
comparison for two to six symbols.

Planned composition: core search/market filters first; expandable technical and
fundamental filters; saved-screen selection beside the query; results table with
coverage and missing-data context. Hide advanced financial-period/scope detail
until requested, but retain every existing input. A missing metric must never be
displayed as zero or counted as a matching observation.

## Stock Research — `/stocks/[symbol]`

**Question:** What does this company do, and what evidence supports my decision?

Current source: `frontend/app/stocks/[symbol]/page.tsx`, `FinancialChart`,
`TechnicalSignalCard`, `ResearchWorkspace`, `MarketNewsFeed`, `WatchlistPicker`,
`TradeModal`. Quote identity, timeframe history, RSI/MACD/SMA, profile, watchlist and
virtual trading coexist with a long sourced-research section.

Planned composition: persistent company/venue/price header; restrained buy/sell
and watchlist actions; primary chart; local Overview, Technicals, Fundamentals,
Statements, News and AI Insights tabs. Preserve accessible keyboard navigation,
period controls, warmup status, publication dates, financial scope and fixture
disclosure. Advanced rights-confirmed import remains available through disclosure.
Do not hide source failures behind an apparently healthy chart.

The company profile's current line clamp needs an intentional “Read more” affordance
if retained; full research details should remain readable on mobile.

### AI Insights within stock research

There are two distinct current contracts:

1. `TechnicalSignalCard` calls `/stocks/{symbol}/prediction`, presenting
   rule-based technical indicators and illustrative scenarios. It explicitly is
   **not a trained ML forecast**. Keep its heuristic/rules label and remove visual
   treatments that imply otherwise.
2. `ResearchWorkspace` calls `/research/{symbol}/prediction?horizon=...`, showing
   evaluated-model availability, horizon, label, probabilities, held-out evaluation
   and explanations if the response supports them. Repository documentation says
   no real prediction artifact is activated; show the actual unavailable state.

Planned analytical layout: model/status first; horizon and as-of context; validated
probabilities only when supplied; evaluation context; SHAP contributions only when
available; methodology and uncertainty. Never turn heuristic strength into class
probability, invent a confidence percentage, activate a demonstration model, or
replace missing SHAP results with an illustrative graphic.

## Portfolio — `/portfolio`

**Question:** How are my simulated holdings doing?

Current source: `frontend/app/portfolio/page.tsx`, `PortfolioRisk`,
`ObservedPerformance`, `VirtualOrderBook`, `LegacyHoldingIdentity`, `PaperReset`.
Existing behavior includes verified summary/holdings, allocation, buy/sell,
historical risk, recorded equity observations, pending-order management, identity
confirmation and preserved-history reset.

Planned hierarchy: one dominant portfolio value with smaller invested/P&L/cash
context; holdings table as primary content; restrained allocation with a table
alternative; local Performance, Risk and Orders views. Keep the exact existing
definitions of cash, holdings value, total/net worth, realized and unrealized P&L.
Do not label a hypothetical historical risk scenario as account performance.

Observed account performance uses saved virtual-account equity and explicit flow
boundaries. Benchmark/return charts appear only when the existing response supplies
aligned, valid observations. Missing quotes or holdings are unavailable, not an
empty portfolio or invented purchase-price valuation.

### Risk Analysis within portfolio

`PortfolioRisk` models current holding/cash weights over adjusted historical daily
returns. It is a current-weight daily-rebalanced scenario, not a reconstruction of
the account. Preserve limits, minimum observations, dates, source/adjustment status,
benchmark alignment, null metrics and methodology. Use a compact metrics definition
list and readable allocations/correlations; financial risks need text as well as
color.

## Paper Trading — portfolio/order context and `/wallet`

**Question:** How can I practice an order and understand the outcome?

Current source: `TradeModal`, `VirtualOrderBook`, `frontend/app/wallet/page.tsx`.
Virtual buy/sell, server fees, confirmation, pending limits, cancellations, fill
details, reserved/spendable cash, history and CSV ledger export already exist.

Planned workflow: clear “Virtual trading” context; choose instrument; enter order;
review quantity, price/source, charges, reserved cash and assumptions; confirm;
show outcome or a safe retry. Retain the idempotency key across ambiguous retries.
Avoid financial green/red as the only buy/sell signifier. Keep ledger export and
cash reconciliation; no deposit/withdraw/broker-connect controls are invented.
Account reset remains a distinct, explicitly confirmed action with history retained.

## Strategy Lab — `/backtesting`

**Question:** How would my explicit strategy rules have behaved historically?

Current source: `frontend/app/backtesting/page.tsx`, `StrategyLibrary`.
Built-in/custom entry/exit conditions, capital/position/cost/slippage assumptions,
source/adjustment opt-ins, backtest execution, saved runs, strategy reuse,
trade/equity/drawdown results, benchmarks, comparison and grounded explanations
already exist.

Planned composition: guided Setup → Rules → Capital & risk → Review/run;
advanced options disclosed; saved strategies/runs in a deliberate library surface;
results give execution/source assumptions before performance figures. Charts and
trade tables should be adjacent to the question they answer. Never imply the
best historical strategy predicts future performance. Keep “unverified adjustment”
and development-data opt-ins explicit and unchecked unless the user selected them.
AI explanations describe saved server-calculated metrics; they do not calculate or
validate backtests.

## News & Research — existing news surfaces and `/reports`

**Question:** What sourced information matters, and what have I saved?

Current sources: `MarketNewsFeed`, stock `ResearchWorkspace`,
`frontend/app/reports/page.tsx`. Reports save immutable stock/portfolio/risk
snapshots, original user notes, source manifests and JSON/CSV/PDF exports, with
grounded saved-field explanations. Owned news synchronizes/imports retain publisher,
publication date, excerpts and model-sentiment availability.

Planned editorial presentation: readable headlines, publisher/time, related
instrument, permitted excerpt/summary, sentiment status when supplied, and real
source links. Separate saved reports from the reading feed through clear local
views. Do not call user-authored notes verified facts, supplied URLs verified
provenance, or sentiment an objective investment recommendation. Keep export,
delete, fixture visibility and import rights intact.

## Authentication and onboarding

Routes: `/login`, `/register`, `/forgot-password`, `/reset-password`,
`/verify-email`, `/onboarding`. Existing forms support credential entry,
acknowledged terms/privacy/risk, recovery/verification and experience/goals/risk
preferences.

Planned composition: compact plain surfaces, 24–28px headings, 14px body, clear
labels, visible focus and one primary action. Remove decorative blurred circles
and excessive shadows. Keep password-manager autocomplete, required validation,
recovery links, backend errors and loading states. Never promise configured SMTP
or weaken consent/session-security behavior. Preserve onboarding save/retry and
step semantics.

## Settings — `/profile`

**Question:** What have I configured, and what can I change?

Current sources: `frontend/app/profile/page.tsx`, `ResearchPreferences`,
`ThemeToggle`, existing alert preferences. Profile fields include phone,
experience, market and bio; recorded consent and research defaults are real data.

Planned local sections: Profile; Appearance; Research defaults; Notifications;
Security & privacy information. Appearance uses the real theme control;
notifications link to the existing alert preference workflow. Do not add fake
MFA, data-export, account-deletion or session-management controls. Existing consent
records are acknowledgements, not regulatory certification or investor suitability.
Keep load-failure protection before saving and clear save success/error feedback.

## Notifications — `/alerts`

**Question:** What crossed a threshold and how will I hear about it?

Preserve four alert metrics (price, volume, session change, adjusted RSI), venue,
threshold/direction, baseline status, manual evaluation, inbox/read state and
delivery preferences. Planned layout separates rule creation/management from the
event inbox. State explicitly that evaluation depends on fresh sourced data and
manual evaluation or a separately configured worker; do not imply continuous
monitoring or enabled email delivery.

## Comparison and administration

`/compare`: retain two-stock heuristic comparison as a direct route and contextual
research action. Label heuristic scores/strength without trained-probability claims.
The common-metric two-to-six comparison in Discover remains a separate existing
workflow.

`/admin`: retain admin-only user/order/system tools and wallet adjustments. Apply
shared readable forms/tables without recasting this as the investor dashboard or
changing authorization. Hide the entry for ordinary users.

## Responsive and acceptance rules for every screen

At 1440/1024/768/390px and both themes: inspect rendered screenshots, not only JSX;
ensure no shell overflow; retain readable numbers and 13–14px table labels; use
labelled table scrolling where wide data cannot responsibly stack; keep chart
controls usable; respect reduced motion; verify focus, dialog/tab/combobox keyboard
behavior and screen-reader alternatives. Preserve explicit loading/empty/error/
unavailable/stale/fixture distinctions. Run affected existing browser journeys,
type checking, lint and production build after implemented stages. A screenshot
alone is not evidence of backend correctness or live provider availability.
