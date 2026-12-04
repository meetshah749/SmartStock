# Current shared layout source

All page routes use this root shell, including authentication routes. Header no longer renders the legacy horizontal full-navigation bar.

## `frontend/app/layout.tsx`

Root HTML, ThemeProvider/AuthProvider placement, skip link, AppShell, global assistant.

```tsx
import type { Metadata } from "next";
import "./globals.css";
import { ThemeProvider } from "@/components/theme/ThemeProvider";
import { AuthProvider } from "@/lib/auth-context";
import { AppShell } from "@/components/layout/AppShell";
import { StockAssistant } from "@/components/assistant/StockAssistant";

export const metadata: Metadata = {
  title: "SmartStock AI — Financial Intelligence & Virtual Trading Platform",
  description: "Stock research, technical analysis, historical backtesting, and simulated trading for learning.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body className="min-h-screen flex flex-col font-sans antialiased selection:bg-brand-primary selection:text-white">
        <ThemeProvider
          attribute="class"
          defaultTheme="light"
          enableSystem
          disableTransitionOnChange
        >
          <AuthProvider>
            <a href="#main-content" className="skip-link">Skip to main content</a>
            <AppShell>{children}</AppShell>
            <StockAssistant />
          </AuthProvider>
        </ThemeProvider>
      </body>
    </html>
  );
}
```

## `frontend/components/layout/AppShell.tsx`

Shared responsive shell: fixed 232px sidebar at lg+, native dialog drawer below lg, sticky Header, max-1600px main and Footer. Props: children.

```tsx
"use client";
import { useEffect, useRef, useState } from "react";
import { usePathname } from "next/navigation";
import { X } from "lucide-react";
import { Header } from "./Header";
import { Sidebar } from "./Sidebar";
import { Footer } from "./Footer";

export function AppShell({ children }: { children: React.ReactNode }) {
  const [navigationOpen, setNavigationOpen] = useState(false);
  const drawerRef = useRef<HTMLDialogElement>(null);
  const pathname = usePathname();
  useEffect(() => {
    const dialog = drawerRef.current;
    if (navigationOpen) dialog?.showModal();
    else dialog?.close();
    const originalOverflow = document.body.style.overflow;
    if (navigationOpen) document.body.style.overflow = "hidden";
    return () => {
      document.body.style.overflow = originalOverflow;
    };
  }, [navigationOpen]);
  useEffect(() => {
    drawerRef.current?.close();
  }, [pathname]);
  return (
    <div className="min-h-screen lg:pl-[232px]">
      <aside className="fixed inset-y-0 left-0 hidden w-[232px] border-r border-border lg:block">
        <Sidebar />
      </aside>
      <dialog
        ref={drawerRef}
        aria-label="Navigation"
        onClose={() => setNavigationOpen(false)}
        onClick={(event) => {
          if (event.target === event.currentTarget) setNavigationOpen(false);
        }}
        className="navigation-drawer"
      >
        <button
          autoFocus
          aria-label="Close navigation"
          onClick={() => setNavigationOpen(false)}
          className="icon-button absolute right-3 top-3 border-white/20 text-[#eaf2ed] hover:bg-white/10"
        >
          <X className="h-4 w-4" />
        </button>
        <Sidebar onNavigate={() => setNavigationOpen(false)} />
      </dialog>
      <div className="flex min-h-screen min-w-0 flex-col">
        <Header
          key={pathname}
          onOpenNavigation={() => setNavigationOpen(true)}
        />
        <main
          id="main-content"
          tabIndex={-1}
          className="mx-auto w-full max-w-[1600px] min-w-0 flex-1 px-4 py-6 sm:px-6 lg:px-9 lg:py-8"
        >
          {children}
        </main>
        <Footer />
      </div>
    </div>
  );
}
```

## `frontend/components/layout/Sidebar.tsx`

Shared grouped navigation, current-route semantics, identity and strategy callout; props: onNavigate?.

```tsx
"use client";
import Link from "next/link";
import { TrendingUp, ShieldCheck, ArrowUpRight } from "lucide-react";
import { usePathname } from "next/navigation";
import { adminNavigation, isActiveRoute, navigation } from "@/lib/navigation";
import { useAuth } from "@/lib/auth-context";

export function Sidebar({ onNavigate }: { onNavigate?: () => void }) {
  const pathname = usePathname();
  const { user } = useAuth();
  return (
    <div className="flex h-full flex-col workspace-navigation">
      <Link
        href="/"
        onClick={onNavigate}
        className="flex h-16 shrink-0 items-center border-b border-white/10 px-5 text-base font-semibold tracking-tight"
      >
        <span className="mr-2.5 flex h-8 w-8 items-center justify-center rounded-xl bg-[#c4ed9f] text-[#143523]"><TrendingUp className="h-5 w-5" /></span>SmartStock{" "}
        <span className="ml-1.5 rounded bg-white/10 px-1.5 py-0.5 text-[10px] font-medium text-[#c4ed9f]">AI</span>
      </Link>
      <nav
        aria-label="Main navigation"
        className="flex-1 space-y-5 overflow-y-auto px-4 py-6"
      >
        {navigation.map((group) => (
          <div key={group.label}>
            <p className="eyebrow mb-2 px-3">{group.label}</p>
            <div className="space-y-1">
              {group.items.map(({ href, label, icon: Icon }) => (
                <Link
                  key={href}
                  href={href}
                  onClick={onNavigate}
                  aria-current={
                    isActiveRoute(pathname, href) ? "page" : undefined
                  }
                  className="sidebar-link"
                >
                  <Icon aria-hidden="true" className="h-4 w-4 shrink-0" />
                  <span>{label}</span>
                </Link>
              ))}
              {group.label === "Account" && user?.is_admin && (
                <Link
                  href={adminNavigation.href}
                  onClick={onNavigate}
                  aria-current={
                    isActiveRoute(pathname, adminNavigation.href)
                      ? "page"
                      : undefined
                  }
                  className="sidebar-link"
                >
                  <adminNavigation.icon
                    aria-hidden="true"
                    className="h-4 w-4"
                  />
                  {adminNavigation.label}
                </Link>
              )}
            </div>
          </div>
        ))}
      </nav>
      <div className="m-4 rounded-xl border border-white/10 bg-white/5 p-4 text-xs leading-relaxed text-[#b7c9bf]">
        <ShieldCheck className="mb-3 h-5 w-5 text-[#c4ed9f]" />
        <p className="font-semibold text-white">A place to build conviction.</p>
        <p className="mt-2">Research thoughtfully. Practice with virtual funds.</p>
        <Link href="/backtesting" onClick={onNavigate} className="mt-4 inline-flex items-center gap-2 font-semibold text-[#d3f5ad]">Explore the strategy lab <ArrowUpRight className="h-3.5 w-3.5" /></Link>
      </div>
    </div>
  );
}
```

## `frontend/components/layout/Header.tsx`

Sticky global stock search, page context, mobile navigation trigger, theme toggle and account menu; props: onOpenNavigation.

```tsx
"use client";
import { usePathname } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { ChevronDown, LogOut, Menu, UserRound, Wallet } from "lucide-react";
import { ThemeToggle } from "@/components/theme/ThemeToggle";
import { StockSearch } from "@/components/market/StockSearch";
import { useAuth } from "@/lib/auth-context";

export function Header({ onOpenNavigation }: { onOpenNavigation: () => void }) {
  const { user, logout } = useAuth();
  const pathname = usePathname();
  const section = pathname === "/" ? "Overview" : pathname.split("/")[1].replaceAll("-", " ");
  const [open, setOpen] = useState(false);
  const menuRef = useRef<HTMLDivElement>(null);
  const buttonRef = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    if (!open) return;
    const dismiss = (event: PointerEvent) => {
      if (!menuRef.current?.contains(event.target as Node)) setOpen(false);
    };
    const escape = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setOpen(false);
        buttonRef.current?.focus();
      }
    };
    document.addEventListener("pointerdown", dismiss);
    document.addEventListener("keydown", escape);
    return () => {
      document.removeEventListener("pointerdown", dismiss);
      document.removeEventListener("keydown", escape);
    };
  }, [open]);
  return (
    <header className="sticky top-0 z-30 flex min-h-16 items-center gap-3 border-b border-border bg-surface-card px-4 py-3 sm:px-6 lg:px-9">
      <button
        onClick={onOpenNavigation}
        aria-label="Open navigation"
        aria-haspopup="dialog"
        className="icon-button lg:hidden"
      >
        <Menu className="h-5 w-5" />
      </button>
      <div className="hidden min-w-40 items-center gap-2 text-xs text-txt-muted xl:flex"><span>Workspace</span><span className="text-border">/</span><span className="capitalize font-medium text-txt-primary">{section}</span></div>
      <div className="ml-auto min-w-0 flex-1 lg:max-w-md">
        <StockSearch compact label="Global stock search" shortcut />
      </div>
      <div className="flex shrink-0 items-center gap-2 sm:gap-3">
        <ThemeToggle />
        {user ? (
          <div className="relative" ref={menuRef}>
            <button
              ref={buttonRef}
              onClick={() => setOpen(!open)}
              aria-expanded={open}
              aria-controls="account-navigation"
              aria-label="Account navigation"
              className="flex min-h-9 items-center gap-2 rounded-xl border border-border px-2.5 text-sm hover:bg-surface-elevated"
            >
              <UserRound className="h-4 w-4 text-txt-muted" />
              <span className="hidden max-w-28 truncate sm:inline">
                {user.full_name}
              </span>
              <ChevronDown className="h-3 w-3 text-txt-muted" />
            </button>
            {open && (
              <div
                id="account-navigation"
                className="absolute right-0 top-full z-50 mt-2 w-64 rounded-md border border-border bg-surface-card p-2 shadow-lg"
              >
                <div className="mb-1 border-b border-border px-3 py-2">
                  <p className="truncate text-sm font-medium">
                    {user.full_name}
                  </p>
                  <p className="truncate text-xs text-txt-muted">
                    {user.email}
                  </p>
                </div>
                <Link
                  href="/profile"
                  onClick={() => setOpen(false)}
                  className="sidebar-link"
                >
                  <UserRound className="h-4 w-4" />
                  Profile & settings
                </Link>
                <Link
                  href="/wallet"
                  onClick={() => setOpen(false)}
                  className="sidebar-link"
                >
                  <Wallet className="h-4 w-4" />
                  Paper wallet
                </Link>
                <button
                  onClick={() => {
                    setOpen(false);
                    void logout();
                  }}
                  className="sidebar-link w-full text-left"
                >
                  <LogOut className="h-4 w-4" />
                  Log out
                </button>
              </div>
            )}
          </div>
        ) : (
          <Link
            href="/login"
            className="rounded-md border border-border px-3 py-2 text-xs font-medium hover:bg-surface-elevated"
          >
            Log in
          </Link>
        )}
      </div>
    </header>
  );
}
```

## `frontend/components/layout/Footer.tsx`

Research, simulation and historical-performance disclosures; no props.

```tsx
export function Footer() {
  return (
    <footer className="border-t border-border px-4 py-5 text-xs leading-relaxed text-txt-muted sm:px-6 lg:px-8">
      <div className="mx-auto max-w-7xl">
        <p>
          <span className="font-medium text-txt-secondary">
            Research & simulation.
          </span>{" "}
          Trades use virtual funds. Technical signals are rule-based scores, not
          calibrated probabilities or guaranteed returns. Historical results do
          not establish future performance.
        </p>
        <p className="mt-2">SmartStock AI · Educational research workspace</p>
      </div>
    </footer>
  );
}
```

## `frontend/lib/navigation.ts`

Complete navigation mapping and active-route helper. This is the menu definition, not a client router.

```ts
import {
  Bookmark,
  Bell,
  Filter,
  BriefcaseBusiness,
  CircleUserRound,
  FlaskConical,
  Globe2,
  LayoutDashboard,
  ListChecks,
  Scale,
  ShieldCheck,
  Wallet,
  FileText,
} from "lucide-react";

export const navigation = [
  {
    label: "Workspace",
    items: [
      { href: "/", label: "Overview", icon: LayoutDashboard },
      { href: "/stocks", label: "Markets", icon: Globe2 },
      { href: "/watchlists", label: "Watchlists", icon: Bookmark },
      { href: "/screener", label: "Screener", icon: Filter },
      { href: "/alerts", label: "Alerts", icon: Bell },
      { href: "/reports", label: "Reports", icon: FileText },
      { href: "/compare", label: "Compare stocks", icon: Scale },
    ],
  },
  {
    label: "Portfolio",
    items: [
      { href: "/portfolio", label: "My portfolio", icon: BriefcaseBusiness },
      { href: "/wallet", label: "Paper wallet", icon: Wallet },
    ],
  },
  {
    label: "Quant Lab",
    items: [{ href: "/backtesting", label: "Backtesting", icon: FlaskConical }],
  },
  {
    label: "Account",
    items: [
      { href: "/profile", label: "Profile & settings", icon: CircleUserRound },
      { href: "/onboarding", label: "Investment profile", icon: ListChecks },
    ],
  },
];
export const adminNavigation = {
  href: "/admin",
  label: "Administration",
  icon: ShieldCheck,
};
export function isActiveRoute(pathname: string, href: string) {
  return href === "/"
    ? pathname === "/"
    : pathname === href || pathname.startsWith(`${href}/`);
}
```
