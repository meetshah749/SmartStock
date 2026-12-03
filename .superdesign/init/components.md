# Shared primitives
Existing custom components; no UI kit.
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
## frontend/components/theme/ThemeToggle.tsx

```tsx
"use client";

import * as React from "react";
import { Moon, Sun } from "lucide-react";
import { useTheme } from "next-themes";

export function ThemeToggle() {
  const { resolvedTheme: theme, setTheme } = useTheme();
  const [mounted, setMounted] = React.useState(false);

  React.useEffect(() => {
    setMounted(true);
  }, []);

  if (!mounted) {
    return (
      <div className="w-9 h-9 rounded-lg bg-surface-card border border-border animate-pulse" />
    );
  }

  return (
    <button
      onClick={() => setTheme(theme === "light" ? "dark" : "light")}
      className="p-2 rounded-lg bg-surface-card border border-border text-txt-secondary hover:text-txt-primary hover:border-brand-primary transition-all duration-200 flex items-center justify-center"
      aria-label="Toggle Theme"
      title={theme === "light" ? "Switch to Midnight Finance Dark Mode" : "Switch to Clean Market Light Mode"}
    >
      {theme === "light" ? (
        <Moon className="w-4 h-4 text-brand-primary" />
      ) : (
        <Sun className="w-4 h-4 text-warning" />
      )}
    </button>
  );
}

```
## frontend/components/auth/ProtectedRoute.tsx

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

  return <>{children}</>;
}

```
