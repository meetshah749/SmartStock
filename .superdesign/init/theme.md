# Current theme: compact source-of-truth summary

This records the green/graphite working-tree UI. The new user-requested Slate & Cobalt palette belongs in the proposed design-system specification and must not be mistaken for already implemented tokens.

| Semantic group | Light `.light` | Default `:root` / `.dark` |
| --- | --- | --- |
| Main / secondary | `#f4f6f3` / `#edf1ec` | `#111a19` / `#0c1514` |
| Card / elevated | `#FFFFFF` / `#eef3ed` | `#192321` / `#22302c` |
| Border | `#dce3db` | `#34423e` |
| Brand primary / bright / deep | `#176c50` / `#176449` / `#11543d` | `#176c50` / `#87dfb5` / `#11543d` |
| Text primary / secondary / muted | `#182b24` / `#465950` / `#53645a` | `#f5f5f5` / `#c7c7ce` / `#a5b8ad` |
| Profit / profit-light | `#047857` / `#047857` | `#10B981` / `#34D399` |
| Loss / loss-light | `#b42335` / `#EF4444` | `#fb8585` / `#F87171` |
| Warning / info | `#D97706` / `#0891B2` | `#F59E0B` / `#06B6D4` |
| AI violet / light | `#7C3AED` / `#6d28d9` | `#8B5CF6` / `#A78BFA` |

- Fixed navigation uses separate hardcoded green values in both themes: background `#10251e`, text `#eaf2ed`, muted links `#b7c9bf`, selected background `#254534` and text `#d3f5ad`; the paper-account block is `#153b2b`. A global palette change alone will not replace these colors.
- Sans preference is Inter, system-ui, -apple-system; mono preference is JetBrains Mono, Courier New. This is a font-family declaration, not proof of bundled/downloaded font assets. Body is 14px. Shared heading is 18px/semibold; many inline labels are 10-12px, and some page headings/financial values are 30-36px.
- `.font-numeric` supplies tabular-nums and lining-nums. Default Tailwind 4px spacing applies; container padding is 32px. Main padding is 16/24/36px with 1600px max width; desktop sidebar is 232px.
- Explicit Tailwind radius aliases: sm 4px, md 6px, lg 8px; existing `rounded-xl` (12px) and `rounded-2xl` (16px) are used frequently despite those aliases.
- `.workspace-panel` has a 16px radius, 1px border and `0 3px 12px rgb(15 35 25 / 2%)` shadow. Global `.shadow-xl` is overridden to `0 4px 20px rgb(15 35 25 / 4%)`.
- Default breakpoints: sm 640px, md 768px, lg 1024px, xl 1280px, 2xl 1536px; container's 2xl max-width setting is 1400px. The sidebar changes to a native dialog drawer below 1024px.
- Theme is controlled by a class via next-themes. Root layout defaults to light and enables system preference. Shared focus-visible outline uses brand-bright, 2px width and 3px offset. Reduced-motion media query suppresses animation/transition durations. Sidebar scrollbar is visually hidden while scrolling remains available.
- No SVG/raster logo or local font asset was found in the frontend tree. Source identity uses text plus a Lucide TrendingUp icon; do not invent a replacement logo asset.

# Complete raw theme source

## `frontend/tailwind.config.js`

Tailwind token mappings and font preferences.

```js
/** @type {import('tailwindcss').Config} */
module.exports = {
  darkMode: ["class"],
  content: [
    "./pages/**/*.{ts,tsx}",
    "./components/**/*.{ts,tsx}",
    "./app/**/*.{ts,tsx}",
    "./src/**/*.{ts,tsx}",
  ],
  theme: {
    container: {
      center: true,
      padding: "2rem",
      screens: {
        "2xl": "1400px",
      },
    },
    extend: {
      colors: {
        border: "var(--border)",
        input: "var(--border)",
        ring: "var(--brand-primary)",
        background: "var(--bg-main)",
        foreground: "var(--text-primary)",

        // Midnight Finance Custom Tokens
        brand: {
          primary: "var(--brand-primary)",
          bright: "var(--brand-bright)",
          deep: "var(--brand-deep)",
        },
        surface: {
          main: "var(--bg-main)",
          secondary: "var(--bg-secondary)",
          card: "var(--bg-card)",
          elevated: "var(--bg-elevated)",
        },
        financial: {
          profit: "var(--profit)",
          profitLight: "var(--profit-light)",
          loss: "var(--loss)",
          lossLight: "var(--loss-light)",
          warning: "var(--warning)",
          info: "var(--info)",
        },
        ai: {
          violet: "var(--ai-violet)",
          light: "var(--ai-light)",
        },
        txt: {
          primary: "var(--text-primary)",
          secondary: "var(--text-secondary)",
          muted: "var(--text-muted)",
        },
      },
      borderRadius: {
        lg: "0.5rem",
        md: "0.375rem",
        sm: "0.25rem",
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "-apple-system", "sans-serif"],
        mono: ["JetBrains Mono", "Courier New", "monospace"],
      },
    },
  },
  plugins: [],
};
```

## `frontend/app/globals.css`

All current global colors and shared selectors, including the existing working-tree scrollbar edit.

```css
@tailwind base;
@tailwind components;
@tailwind utilities;

@layer base {
  /* Graphite workspace. Semantic tokens are shared by all existing pages. */
  :root,
  .dark {
    --bg-main: #111a19;
    --bg-secondary: #0c1514;
    --bg-card: #192321;
    --bg-elevated: #22302c;
    --border: #34423e;

    --brand-primary: #176c50;
    --brand-bright: #87dfb5;
    --brand-deep: #11543d;

    --profit: #10B981;
    --profit-light: #34D399;

    --loss: #fb8585;
    --loss-light: #F87171;

    --warning: #F59E0B;
    --info: #06B6D4;

    --ai-violet: #8B5CF6;
    --ai-light: #A78BFA;

    --text-primary: #f5f5f5;
    --text-secondary: #c7c7ce;
    --text-muted: #a5b8ad;
  }

  /* Clean Market Light Theme */
  .light {
    --bg-main: #f4f6f3;
    --bg-secondary: #edf1ec;
    --bg-card: #FFFFFF;
    --bg-elevated: #eef3ed;
    --border: #dce3db;

    --brand-primary: #176c50;
    --brand-bright: #176449;
    --brand-deep: #11543d;

    --profit: #047857;
    --profit-light: #047857;

    --loss: #b42335;
    --loss-light: #EF4444;

    --warning: #D97706;
    --info: #0891B2;

    --ai-violet: #7C3AED;
    --ai-light: #6d28d9;

    --text-primary: #182b24;
    --text-secondary: #465950;
    --text-muted: #53645a;
  }

  body {
    background-color: var(--bg-main);
    color: var(--text-primary);
    font-feature-settings: "cv02", "cv03", "cv04", "cv11";
    font-size: 14px;
  }
}

@layer components {
  .eyebrow { @apply text-[11px] font-semibold uppercase tracking-wider text-txt-muted; }
  .sidebar-link { @apply flex min-h-9 items-center gap-3 rounded-md px-3 py-2 text-sm text-txt-secondary transition-colors hover:bg-surface-elevated hover:text-txt-primary; }
  .sidebar-link[aria-current="page"] { @apply bg-surface-elevated font-medium text-txt-primary; }
  .icon-button { @apply inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-md border border-border text-txt-secondary transition-colors hover:bg-surface-elevated hover:text-txt-primary; }
}

.navigation-drawer {
  position: fixed;
  inset: 0 auto 0 0;
  margin: 0;
  padding: 0;
  width: min(300px, 90vw);
  height: 100dvh;
  max-height: 100dvh;
  color: var(--text-primary);
  background: var(--bg-secondary);
  border: 0;
  border-right: 1px solid var(--border);
}
.navigation-drawer::backdrop { background: rgb(0 0 0 / 55%); }

/* Tabular Numbers for Prices and Percentages */
.font-numeric {
  font-variant-numeric: tabular-nums lining-nums;
}

/* Glassmorphism utility surfaces */
.glass-panel {
  background: var(--bg-card);
  border: 1px solid var(--border);
}

/* Keyboard access and motion preferences apply across the existing theme. */
:focus-visible {
  outline: 2px solid var(--brand-bright);
  outline-offset: 3px;
}
.skip-link {
  position: fixed;
  top: -100px;
  left: 1rem;
  z-index: 100;
  padding: 0.75rem 1rem;
  background: var(--bg-card);
  color: var(--text-primary);
}
.skip-link:focus { top: 1rem; }
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.01ms !important;
    scroll-behavior: auto !important;
  }
}

/* Shared research workspace surfaces. */
@layer components {
  .workspace-panel { @apply rounded-2xl border border-border bg-surface-card; box-shadow: 0 3px 12px rgb(15 35 25 / 2%); }
  .workspace-heading { @apply text-lg font-semibold tracking-tight; }
  .workspace-link { @apply inline-flex items-center gap-2 text-xs font-semibold text-brand-bright hover:underline; }
  .workspace-button { @apply inline-flex min-h-10 items-center justify-center gap-2 rounded-xl bg-brand-primary px-4 py-2 text-sm font-semibold text-white transition-colors hover:bg-brand-deep; }
  .workspace-navigation { background: #10251e; color: #eaf2ed; }
  .workspace-navigation .eyebrow { color: #a5bbb0; font-size: 10px; letter-spacing: .12em; }
  .workspace-navigation .sidebar-link { color: #b7c9bf; min-height: 42px; border-radius: 10px; font-size: 13px; }
  .workspace-navigation .sidebar-link:hover { color: #fff; background: #1c392d; }
  .workspace-navigation .sidebar-link[aria-current="page"] { color: #d3f5ad; background: #254534; box-shadow: inset 3px 0 #c4ed9f; }
}

/* Sidebar never shows a scrollbar; the nav stays scrollable by wheel/trackpad. */
.workspace-navigation nav {
  scrollbar-width: none;
  -ms-overflow-style: none;
}
.workspace-navigation nav::-webkit-scrollbar {
  display: none;
}

.shadow-xl { box-shadow: 0 4px 20px rgb(15 35 25 / 4%); }

.market-index-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 220px), 1fr)); gap: 12px; }
```

## `frontend/components/theme/ThemeProvider.tsx`

Theme wrapper.

```tsx
"use client";

import * as React from "react";
import { ThemeProvider as NextThemesProvider } from "next-themes";
import { type ThemeProviderProps } from "next-themes/dist/types";

export function ThemeProvider({ children, ...props }: ThemeProviderProps) {
  return <NextThemesProvider {...props}>{children}</NextThemesProvider>;
}
```

## `frontend/components/theme/ThemeToggle.tsx`

Theme control and mounted state.

```tsx
"use client";

import * as React from "react";
import { Moon, Sun } from "lucide-react";
import { useTheme } from "next-themes";

export function ThemeToggle() {
  const { resolvedTheme: theme, setTheme } = useTheme();
  const [mounted, setMounted] = React.useState(false);

  React.useEffect(() => {
    queueMicrotask(() => setMounted(true));
  }, []);

  if (!mounted) {
    return (
      <div className="w-9 h-9 rounded-lg bg-surface-card border border-border animate-pulse" />
    );
  }

  return (
    <button
      onClick={() => setTheme(theme === "light" ? "dark" : "light")}
      className="icon-button"
      aria-label="Toggle Theme"
      title={theme === "light" ? "Switch to dark mode" : "Switch to light mode"}
    >
      {theme === "light" ? (
        <Moon className="w-4 h-4 text-brand-primary" />
      ) : (
        <Sun className="w-4 h-4 text-txt-secondary" />
      )}
    </button>
  );
}
```
