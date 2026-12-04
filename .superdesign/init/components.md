# Current shared UI source

Refreshed from the working tree on 4 December 2026. React 18.3 + Next.js 16.5 App Router, TypeScript, Tailwind 3, next-themes, Lucide React and Recharts. Custom JSX/CSS primitives; no component-kit dependency. These files describe the current rendered UI, not the proposed Slate & Cobalt redesign. No application code or API contract is changed by this inventory.

## `frontend/components/ui/DataState.tsx`

DataState: shared loading/status/error/retry state. Props: title, description?, loading?, onRetry?.

```tsx
import { AlertCircle, Loader2 } from "lucide-react";
export function DataState({
  title,
  description,
  loading = false,
  onRetry,
}: {
  title: string;
  description?: string;
  loading?: boolean;
  onRetry?: () => void;
}) {
  return (
    <div
      role={onRetry ? "alert" : "status"}
      className="flex flex-wrap items-center gap-3 rounded-md border border-border bg-surface-card p-4 text-sm"
    >
      {loading ? (
        <Loader2
          aria-hidden="true"
          className="h-4 w-4 shrink-0 animate-spin text-txt-muted"
        />
      ) : (
        <AlertCircle
          aria-hidden="true"
          className="h-4 w-4 shrink-0 text-txt-muted"
        />
      )}
      <div className="min-w-0 flex-1">
        <p className="font-medium">{title}</p>
        {description && (
          <p className="mt-1 text-xs text-txt-muted">{description}</p>
        )}
      </div>
      {onRetry && (
        <button
          onClick={onRetry}
          className="rounded-md border border-border px-3 py-2 text-xs font-medium hover:bg-surface-elevated"
        >
          Try again
        </button>
      )}
    </div>
  );
}
```

## `frontend/components/theme/ThemeProvider.tsx`

ThemeProvider: next-themes wrapper. Props: standard ThemeProviderProps and children.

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

ThemeToggle: mounted light/dark switch with an accessible label; no props.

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

## `frontend/components/auth/ProtectedRoute.tsx`

ProtectedRoute: visible verification state and route protection UX; props: children. Authentication internals are deliberately not duplicated here.

```tsx
"use client";

import React, { useEffect } from "react";
import { useRouter, usePathname } from "next/navigation";
import { useAuth } from "@/lib/auth-context";
import { Lock } from "lucide-react";

export function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const { user, loading } = useAuth();
  const router = useRouter();
  const pathname = usePathname();

  useEffect(() => {
    if (!loading && !user) {
      router.push(`/login?redirect=${encodeURIComponent(pathname)}`);
    }
  }, [user, loading, router, pathname]);

  if (loading) {
    return (
      <div className="min-h-[60vh] flex flex-col items-center justify-center gap-3 text-txt-muted text-xs animate-pulse">
        <div className="w-10 h-10 rounded-xl bg-surface-card border border-border flex items-center justify-center text-brand-bright">
          <Lock className="w-5 h-5" />
        </div>
        <span>Verifying Security Credentials...</span>
      </div>
    );
  }

  if (!user) {
    return null;
  }

  return <React.Fragment key={user.id}>{children}</React.Fragment>;
}
```

## `frontend/components/market/StockSearch.tsx`

StockSearch: shared combobox used globally and within research. Props: label?, compact?, shortcut?. Includes labelled results, keyboard navigation and retry UI.

```tsx
"use client";
import { useEffect, useId, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { Loader2, Search, X } from "lucide-react";
import {
  fetchMarketArray,
  formatMarketPrice,
  isSearchResult,
  type StockSearchResult,
} from "@/lib/market-client";

export function StockSearch({
  label = "Search stocks",
  compact = false,
  shortcut = false,
}: {
  label?: string;
  compact?: boolean;
  shortcut?: boolean;
}) {
  const router = useRouter();
  const id = useId();
  const inputRef = useRef<HTMLInputElement>(null);
  const rootRef = useRef<HTMLDivElement>(null);
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<StockSearchResult[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(-1);
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    if (open && active >= 0)
      document
        .getElementById(`${id}-option-${active}`)
        ?.scrollIntoView({ block: "nearest" });
  }, [active, id, open]);

  useEffect(() => {
    if (!query.trim()) return;
    const controller = new AbortController();
    const timer = setTimeout(async () => {
      try {
        const rows = await fetchMarketArray(
          `/api/v1/stocks/search?q=${encodeURIComponent(query.trim())}`,
          AbortSignal.any([controller.signal, AbortSignal.timeout(12000)]),
        );
        if (!rows.every(isSearchResult))
          throw new Error(
            "The market provider returned incomplete search results.",
          );
        if (!controller.signal.aborted) {
          setResults(rows);
          setError("");
        }
      } catch (cause) {
        if (!controller.signal.aborted)
          setError(
            cause instanceof Error && cause.name !== "TimeoutError"
              ? cause.message
              : "Search timed out. Please try again.",
          );
      } finally {
        if (!controller.signal.aborted) setLoading(false);
      }
    }, 250);
    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, [query, attempt]);

  useEffect(() => {
    const dismiss = (event: PointerEvent) => {
      if (!rootRef.current?.contains(event.target as Node)) setOpen(false);
    };
    const focusSearch = (event: KeyboardEvent) => {
      const target = event.target as HTMLElement;
      if (
        shortcut &&
        (event.metaKey || event.ctrlKey) &&
        event.key.toLowerCase() === "k" &&
        !target.closest('input, textarea, select, [contenteditable="true"]')
      ) {
        event.preventDefault();
        inputRef.current?.focus();
      }
    };
    document.addEventListener("pointerdown", dismiss);
    document.addEventListener("keydown", focusSearch);
    return () => {
      document.removeEventListener("pointerdown", dismiss);
      document.removeEventListener("keydown", focusSearch);
    };
  }, [shortcut]);

  const select = (symbol: string) => {
    setOpen(false);
    setQuery("");
    router.push(`/stocks/${encodeURIComponent(symbol)}`);
  };
  const expanded = open && !!query.trim();
  return (
    <div
      ref={rootRef}
      className={`relative w-full ${compact ? "max-w-lg" : "max-w-2xl"}`}
      onBlur={(event) => {
        if (!event.currentTarget.contains(event.relatedTarget as Node))
          setOpen(false);
      }}
    >
      <div className="relative flex items-center">
        <Search
          aria-hidden="true"
          className="pointer-events-none absolute left-3 h-4 w-4 text-txt-muted"
        />
        <input
          ref={inputRef}
          id={id}
          role="combobox"
          aria-label={label}
          aria-autocomplete="list"
          aria-haspopup="listbox"
          aria-expanded={expanded}
          aria-controls={expanded ? `${id}-results` : undefined}
          aria-activedescendant={
            expanded && active >= 0 ? `${id}-option-${active}` : undefined
          }
          autoComplete="off"
          value={query}
          onChange={(event) => {
            const value = event.target.value;
            setQuery(value);
            setResults([]);
            setActive(-1);
            setError("");
            setLoading(!!value.trim());
            setOpen(!!value.trim());
          }}
          onFocus={() => {
            if (query.trim()) setOpen(true);
          }}
          onKeyDown={(event) => {
            if (event.key === "Escape") {
              event.stopPropagation();
              setOpen(false);
              setActive(-1);
            }
            if (
              (event.key === "ArrowDown" || event.key === "ArrowUp") &&
              results.length
            ) {
              event.preventDefault();
              setOpen(true);
              setActive((index) =>
                event.key === "ArrowDown"
                  ? (index + 1) % results.length
                  : index <= 0
                    ? results.length - 1
                    : index - 1,
              );
            }
            if (
              event.key === "Enter" &&
              expanded &&
              active >= 0 &&
              results[active]
            ) {
              event.preventDefault();
              select(results[active].symbol);
            }
          }}
          placeholder={
            compact
              ? "Search stocks…"
              : "Search by company or symbol, e.g. RELIANCE"
          }
          className={`w-full rounded-md border border-border bg-surface-card pl-9 pr-10 text-sm text-txt-primary placeholder:text-txt-muted focus:border-brand-primary ${compact ? "h-9" : "h-12"}`}
        />
        {query ? (
          <button
            aria-label={`Clear ${label.toLowerCase()}`}
            onClick={() => {
              setQuery("");
              setResults([]);
              setOpen(false);
              setLoading(false);
              inputRef.current?.focus();
            }}
            className="absolute right-2 flex h-7 w-7 items-center justify-center rounded text-txt-muted hover:bg-surface-elevated"
          >
            <X className="h-4 w-4" />
          </button>
        ) : (
          shortcut && (
            <kbd
              aria-hidden="true"
              className="pointer-events-none absolute right-2 hidden text-[10px] text-txt-muted sm:block"
            >
              ⌘/Ctrl K
            </kbd>
          )
        )}
      </div>
      {expanded && (
        <div className="absolute left-0 right-0 top-full z-50 mt-2 overflow-hidden rounded-md border border-border bg-surface-card shadow-xl">
          <div aria-live="polite" className="sr-only">
            {loading ? "Searching" : error || `${results.length} results`}
          </div>
          {loading && (
            <p className="flex items-center gap-2 p-4 text-sm text-txt-muted">
              <Loader2 className="h-4 w-4 animate-spin" />
              Searching stocks…
            </p>
          )}
          {error && (
            <div role="alert" className="p-4 text-sm">
              <p>{error}</p>
              <button
                className="mt-2 text-brand-bright hover:underline"
                onClick={() => {
                  setError("");
                  setLoading(true);
                  setAttempt((value) => value + 1);
                }}
              >
                Retry search
              </button>
            </div>
          )}
          {!loading && !error && results.length === 0 && (
            <p className="p-4 text-sm text-txt-muted">
              No matches for “{query}”. Try a symbol or company name.
            </p>
          )}
          <ul
            role="listbox"
            aria-label={`${label} results`}
            id={`${id}-results`}
            className="max-h-80 overflow-y-auto"
          >
            {!loading &&
              !error &&
              results.map((stock, index) => (
                <li
                  key={`${stock.exchange}:${stock.symbol}`}
                  id={`${id}-option-${index}`}
                  role="option"
                  aria-selected={active === index}
                  onMouseDown={(event) => event.preventDefault()}
                  onMouseMove={() => setActive(index)}
                  onClick={() => select(stock.symbol)}
                  className={`flex cursor-pointer items-center justify-between gap-3 border-t border-border px-3 py-3 ${active === index ? "bg-surface-elevated" : "hover:bg-surface-elevated"}`}
                >
                  <span className="min-w-0">
                    <span className="block text-sm font-semibold">
                      {stock.symbol}{" "}
                      <span className="text-xs font-normal text-txt-muted">
                        {stock.exchange}
                      </span>
                    </span>
                    <span className="block truncate text-xs text-txt-muted">
                      {stock.company_name}
                    </span>
                  </span>
                  <span className="shrink-0 text-right font-numeric">
                    <span className="block text-xs font-medium">
                      {formatMarketPrice(stock.price, stock.currency)}
                    </span>
                    <span className="block text-[10px] text-txt-muted">
                      {stock.data_status || "Status unavailable"}
                    </span>
                  </span>
                </li>
              ))}
          </ul>
        </div>
      )}
    </div>
  );
}
```
