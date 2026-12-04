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
        border: "rgb(var(--border-rgb) / <alpha-value>)",
        input: "rgb(var(--border-rgb) / <alpha-value>)",
        ring: "rgb(var(--brand-primary-rgb) / <alpha-value>)",
        background: "rgb(var(--bg-main-rgb) / <alpha-value>)",
        foreground: "rgb(var(--text-primary-rgb) / <alpha-value>)",

        // Midnight Finance Custom Tokens
        brand: {
          primary: "rgb(var(--brand-primary-rgb) / <alpha-value>)",
          bright: "rgb(var(--brand-bright-rgb) / <alpha-value>)",
          deep: "rgb(var(--brand-deep-rgb) / <alpha-value>)",
        },
        surface: {
          main: "rgb(var(--bg-main-rgb) / <alpha-value>)",
          secondary: "rgb(var(--bg-secondary-rgb) / <alpha-value>)",
          card: "rgb(var(--bg-card-rgb) / <alpha-value>)",
          elevated: "rgb(var(--bg-elevated-rgb) / <alpha-value>)",
        },
        financial: {
          profit: "rgb(var(--profit-rgb) / <alpha-value>)",
          profitLight: "rgb(var(--profit-light-rgb) / <alpha-value>)",
          loss: "rgb(var(--loss-rgb) / <alpha-value>)",
          lossLight: "rgb(var(--loss-light-rgb) / <alpha-value>)",
          warning: "rgb(var(--warning-rgb) / <alpha-value>)",
          info: "rgb(var(--info-rgb) / <alpha-value>)",
        },
        ai: {
          violet: "rgb(var(--ai-violet-rgb) / <alpha-value>)",
          light: "rgb(var(--ai-light-rgb) / <alpha-value>)",
        },
        txt: {
          primary: "rgb(var(--text-primary-rgb) / <alpha-value>)",
          secondary: "rgb(var(--text-secondary-rgb) / <alpha-value>)",
          muted: "rgb(var(--text-muted-rgb) / <alpha-value>)",
        },
      },
      borderRadius: {
        lg: "0.5rem",
        md: "0.375rem",
        sm: "0.25rem",
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "-apple-system", "sans-serif"],
        mono: ["IBM Plex Mono", "ui-monospace", "monospace"],
      },
    },
  },
  plugins: [],
};
