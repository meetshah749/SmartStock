# Overview and shared UI redesign

User request: a complete professional overview redesign plus a consistent overall
UI. Reference: Seto Febriant's Capitol investment dashboard on Dribbble
(https://dribbble.com/shots/27437128-Capitol-Investment-Dashboard-UI-Design).
Use its calm spacing, green accents and hierarchy as inspiration; no copied assets.

Build an original overview with an actual provider-backed interactive price chart,
index cards, owned paper-wallet summary, research entry points, tracked movers and
source-backed news. Shared changes cover semantic light/dark palettes, sidebar,
header, spacing, card borders and controls across existing routes. Preserve keyboard
search, account menu, navigation, protected routes, themes and missing-data states.
Never add invented portfolio returns/charts, fake news, simulated market-open badges
or decorative financial data. Fixture status must remain visible.

No backend/schema changes. Test build/type/lint and Chromium/Firefox regression,
theme/responsive/accessibility checks. Inspect actual screenshots. Rebuild/restart
the user's isolated preview after tests; warn before interrupting temporary data.
