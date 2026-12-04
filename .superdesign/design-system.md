# SmartStock — Slate & Cobalt

Modern Investing App — Calm Finance, Clear Decisions. Existing Next16/React18,
Tailwind, next-themes, Lucide and Recharts product. Preserve functionality, routes,
source disclosures and backend contracts. This is a proposed design system, not a
statement that the running green frontend has changed.

Light: canvas #F5F7FA; surface #FFFFFF; primary text #202B3B; secondary #64748B;
small canvas text #58677D; cobalt #355D98; selected #E9EFF8; border #DFE5ED.
Dark: canvas #151B24; surface #1E2733; primary #EDF1F6; secondary #AAB7C7;
accent #7B9FD8; border #303C4D; selected #273344. Dark action text #151B24.
Positive marks #168569, small text #11694F; negative marks #D14D55, small text
#B63A44; warning marks #B7791F, small text #80530C. Dark positive #57C6A3,
negative #F28C95, warning #E2B768. Use signs/labels as well as color.

Inter/system-ui; IBM Plex Mono only for technical identifiers. Titles26/34px600;
sections17/24px600; body14/22px; secondary12–13px; main figures30/38px. Tabular
financial digits. Spacing4/8/12/16/24/32px. Controls8px radius and40px high,44px
mobile targets. Grouped surfaces10–12px, fine borders; shadows only for overlays.
No decorative gradients, glass, giant headings, emoji, glowing AI, four-card KPI
templates, nested card mazes or persistent marketing callouts.

Use whitespace and aligned rows. Distinct layouts for portfolio, research, Markets,
strategy editor and news. Sparse cobalt interactions; green/red only for financial
states. Use SlateSidebar, SlateHeader and WorkspaceFooter as the proposed canvas
shell; no obsolete green Header/WorkspaceSidebar. Define their semantic variables.
No supplied local/uploaded logo exists: use SmartStock AI wordmark, no invented mark.

Navigation uses existing routes only: /, /stocks, /watchlists, /screener, /portfolio,
/wallet, /backtesting, /reports, /alerts, /profile, /onboarding, /compare,
/stocks/[symbol] and current authentication/admin destinations. Risk, AI, trading
and news are contextual existing workflows, not imaginary /risk, /ai, /news routes.
Human labels: Discover, Strategy Lab, Notifications, Settings. Preserve comparisons,
ledger and investment-profile access. No duplicate misleading destination links.

All screenshot financial examples are disposable DEVELOPMENT DATA fixtures, never
real/live accounts. No invented returns, curves, headlines, watchlists or evaluated
predictions. Show missing histories/feeds/models honestly. Market breadth/movers are
the disclosed eight-stock sample, not an exchange. Technical rules differ from
evaluated models; current-weight risk scenarios differ from observed performance.
Retain exact-paise order safeguards and progressive Markets cache/sync contracts.

Responsive:224px desktop sidebar; drawer below1024px; deliberate mobile priorities
and concise summaries, not every desktop panel stacked. No shell overflow. Essential
disclosures12px+, visible focus, labelled controls, chart alternatives, reduced
motion. Ordinary feedback150ms. Complete principles/tokens live in docs/design.
