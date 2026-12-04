# Slate & Cobalt semantic tokens

Proposed system, 4 December 2026. These values specify the approved brief; they
are not yet applied to the running frontend. Use the current Tailwind CSS-variable
mapping rather than creating a second styling system.

| Meaning / existing variable | Light | Dark |
| --- | --- | --- |
| Canvas / `--bg-main` | `#F5F7FA` | `#151B24` |
| Primary surface / `--bg-card` | `#FFFFFF` | `#1E2733` |
| Secondary surface / `--bg-secondary` | `#EEF2F7` | `#19212C` |
| Hover/elevated / `--bg-elevated` | `#E9EFF8` | `#273344` |
| Primary text / `--text-primary` | `#202B3B` | `#EDF1F6` |
| Secondary text / `--text-secondary` | `#64748B` | `#AAB7C7` |
| Small canvas text / `--text-muted` | `#58677D` | `#AAB7C7` |
| Cobalt fill / `--brand-primary` | `#355D98` | `#7B9FD8` |
| Cobalt foreground/link / `--brand-bright` | `#355D98` | `#9AB8E6` |
| Cobalt hover / `--brand-deep` | `#2B4D80` | `#9AB8E6` |
| On primary action / new `--on-brand` | `#FFFFFF` | `#151B24` |
| Border / `--border` | `#DFE5ED` | `#303C4D` |
| Positive data mark | `#168569` | `#57C6A3` |
| Positive small text / `--profit` | `#11694F` | `#57C6A3` |
| Negative data mark | `#D14D55` | `#F28C95` |
| Negative small text / `--loss` | `#B63A44` | `#F28C95` |
| Warning data mark | `#B7791F` | `#E2B768` |
| Warning small text / `--warning` | `#80530C` | `#E2B768` |

Selected light items use soft cobalt `#E9EFF8` with cobalt text. Dark selected items
use `#273344` and `#9AB8E6`. A primary dark action uses dark text on the lighter
accent; keeping hardcoded white text would lose contrast. Keep existing `ai:*`
utility aliases compatible while mapping analytical headings/actions to the
ordinary cobalt/neutral semantics; they must not create a second violet identity.

## Contrast rationale

Calculated using WCAG relative luminance (sRGB). These calculations verify named
color pairs, not complete screen accessibility:

| Text color | On white | On light canvas |
| --- | ---: | ---: |
| Primary `#202B3B` | 14.28:1 | 13.31:1 |
| Supplied secondary `#64748B` | 4.76:1 | 4.43:1 |
| Muted ink `#58677D` | 5.75:1 | 5.36:1 |
| Cobalt `#355D98` | 6.62:1 | 6.17:1 |
| Supplied positive `#168569` | 4.57:1 | 4.26:1 |
| Positive ink `#11694F` | 6.65:1 | 6.20:1 |
| Supplied negative `#D14D55` | 4.28:1 | 3.99:1 |
| Negative ink `#B63A44` | 5.71:1 | 5.32:1 |
| Supplied warning `#B7791F` | 3.64:1 | 3.39:1 |
| Warning ink `#80530C` | 6.64:1 | 6.19:1 |

Keep the supplied palette for appropriate marks and large text; use derived inks
for ordinary text where the supplied pair falls below 4.5:1. Borders are subtle
separators, not the only identification of an input: control fills, labels and
focus rings must also be checked at implementation time. Recalculate contrast for
all dark-theme combinations and disabled/hover/selected states during visual QA.

## Type, spacing and controls

- UI family: Inter, then system-ui/-apple-system/sans-serif. No local Inter font
  file is currently present. Self-host a licensed font asset with its license if
  added during implementation; do not rely solely on an unavailable network font.
- Technical identifiers: IBM Plex Mono with ui-monospace fallback where useful;
  use tabular numerals in the UI family for ordinary prices and portfolio figures.
- Page title: 26/34px, weight600. Section title: 17/24px, weight600. Body:14/22px.
  Secondary:12–13/18–20px. Table:13–14/20px. Main financial value:30/38px, weight600.
- Spacing:4/8/12/16/24/32px. Avoid decorative uppercase labels below12px.
- Radius: controls8px, grouped surfaces10–12px, badges4px. Circular icon buttons
  are optional only when the interaction warrants that shape.
- Heights: ordinary controls40px, dense toolbar36px, mobile primary controls44px.
  Reserve a stable price/feedback row so arriving quotes do not move neighboring rows.
- Dividers:1px semantic border. Shadows only for overlays; ordinary panels use
  borders and alignment. Motion:150ms by default; honor prefers-reduced-motion.

Currency uses a shared `Intl.NumberFormat` policy and actual source currency;
percentages use consistent precision and explicit `+`/`−` signs. Do not change
backend paise values or model outputs to satisfy formatting.
