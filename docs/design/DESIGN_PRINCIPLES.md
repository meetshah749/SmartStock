# SmartStock — Calm Finance, Clear Decisions

Design brief: 4 December 2026. This is the proposed Slate & Cobalt system for the
existing application. Frontend implementation begins after the concrete canvas
direction is reviewed; this document does not claim that screens have been rebuilt.

## Product promise

Help a private investor understand a company, review a paper portfolio, and test an
idea without mistaking a simulation or incomplete source for investment evidence.
Design for those decisions, rather than for the number of features available.

## Composition

- Give each page one clear title and primary action. Use 24–28px semibold titles,
  14px body text, and 12–13px explanatory labels. Financial figures use tabular digits.
- Establish hierarchy with alignment and space before adding another container.
  An overview, a company research page, a holdings table and a strategy editor
  should have different compositions because they answer different questions.
- Keep summary statistics in aligned rows with shared dividers; avoid four equal
  KPI cards as the default page template. Use a bordered surface only when it
  groups a real workflow or separates editable information from its surroundings.
- Charts communicate observed or sourced data. Empty histories receive honest
  explanations and actions, not illustrative curves. A stock-price chart must
  never be relabelled as portfolio performance.
- Move detailed research, imports, simulation assumptions and model evaluation
  into labelled tabs or disclosure. Keep every working action reachable.

## Meaningful color and interaction

Cobalt identifies navigation, selected controls and primary actions. Financial
green/red identify positive/negative observations; signs, labels or icons repeat
their meaning. Neutral surfaces do the visual work. Warnings use amber with a
readable text derivative. AI uses normal analytical presentation rather than a
special violet/glowing visual language.

Use fine borders, 8px controls, 10–12px grouped surfaces and minimal elevation.
Ordinary feedback lasts 120–180ms; reduced-motion disables nonessential transitions.
Keyboard focus is visible. Controls communicate disabled, loading and error states
without changing their dimensions. Confirmation dialogs name the exact virtual
order, reset or deletion and preserve existing safeguards.

## Trust and preservation

Never invent account value, source prices, news, market breadth, forecasts or model
quality. The current market overview is a disclosed eight-stock sample. Missing
licensed feeds and inactive evaluated models remain unavailable. Distinguish:

- recorded market history from explicitly selected benchmark fixtures;
- current-weight historical risk scenarios from observed account performance;
- heuristic technical-rule signals from evaluated model probabilities/explanations;
- available cash, reserved cash, total equity and investment performance;
- quote freshness from transport connectivity.

Preserve backend services, API contracts, exact paise accounting, order idempotency,
ownership checks, authentication/recovery and source provenance. The recent Markets
cursor pagination, normalized IndexedDB storage, partial updates and reconnect logic
are constraints for the new view, not modules to replace as part of styling.

## Responsive product behavior

Desktop uses a restrained sidebar and readable working width. Tablet reduces
navigation overhead. Mobile prioritizes the next useful decision, short summaries
and clear controls instead of stacking every desktop panel. Wide tables get their
own labelled scroll region or deliberate row detail view; the application shell
must not scroll sideways. Essential source/uncertainty text stays visible at 12px
or above. Tooltips supplement labels rather than replacing them.

## Stage acceptance

Each implementation stage must pass type checking, frontend lint, production build,
affected existing browser journeys, keyboard checks, light/dark visual inspection
and 1440/1024/768/390px layout checks. Screenshots and a source/fixture declaration
are evidence. A technically passing page is not automatically visually accepted.
