# Current theme
Dark: navy #0B1020, cards #151F35, borders #263552, text #F8FAFC, blue #3B82F6. Light: #F5F7FB, cards #FFFFFF, text #0F172A. System sans stack with Inter preference; 4px spacing; radii 4/8/12px; Tailwind breakpoints 640/768/1024/1280/1536.
## frontend/app/globals.css

```css
@tailwind base;
@tailwind components;
@tailwind utilities;

@layer base {
  /* Default Midnight Finance Dark Theme */
  :root,
  .dark {
    --bg-main: #0B1020;
    --bg-secondary: #11182B;
    --bg-card: #151F35;
    --bg-elevated: #1B2742;
    --border: #263552;

    --brand-primary: #3B82F6;
    --brand-bright: #60A5FA;
    --brand-deep: #1D4ED8;

    --profit: #10B981;
    --profit-light: #34D399;

    --loss: #EF4444;
    --loss-light: #F87171;

    --warning: #F59E0B;
    --info: #06B6D4;

    --ai-violet: #8B5CF6;
    --ai-light: #A78BFA;

    --text-primary: #F8FAFC;
    --text-secondary: #CBD5E1;
    --text-muted: #94A3B8;
  }

  /* Clean Market Light Theme */
  .light {
    --bg-main: #F5F7FB;
    --bg-secondary: #FFFFFF;
    --bg-card: #FFFFFF;
    --bg-elevated: #F8FAFC;
    --border: #E2E8F0;

    --brand-primary: #2563EB;
    --brand-bright: #3B82F6;
    --brand-deep: #1D4ED8;

    --profit: #059669;
    --profit-light: #10B981;

    --loss: #DC2626;
    --loss-light: #EF4444;

    --warning: #D97706;
    --info: #0891B2;

    --ai-violet: #7C3AED;
    --ai-light: #8B5CF6;

    --text-primary: #0F172A;
    --text-secondary: #475569;
    --text-muted: #64748B;
  }

  body {
    background-color: var(--bg-main);
    color: var(--text-primary);
    font-feature-settings: "cv02", "cv03", "cv04", "cv11";
  }
}

/* Tabular Numbers for Prices and Percentages */
.font-numeric {
  font-variant-numeric: tabular-nums lining-nums;
}

/* Glassmorphism utility surfaces */
.glass-panel {
  background: rgba(21, 31, 53, 0.7);
  backdrop-filter: blur(12px);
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
nav[aria-label="Main navigation"] > a { flex-shrink: 0; }
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.01ms !important;
    scroll-behavior: auto !important;
  }
}

```
## frontend/tailwind.config.js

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
        lg: "0.75rem",
        md: "0.5rem",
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
## frontend/components/theme/ThemeProvider.tsx

```tsx
"use client";

import * as React from "react";
import { ThemeProvider as NextThemesProvider } from "next-themes";
import { type ThemeProviderProps } from "next-themes/dist/types";

export function ThemeProvider({ children, ...props }: ThemeProviderProps) {
  return <NextThemesProvider {...props}>{children}</NextThemesProvider>;
}

```
