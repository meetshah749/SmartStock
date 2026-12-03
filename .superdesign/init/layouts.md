# Shared layouts
## frontend/app/layout.tsx

```tsx
import type { Metadata } from "next";
import "./globals.css";
import { ThemeProvider } from "@/components/theme/ThemeProvider";
import { AuthProvider } from "@/lib/auth-context";
import { Header } from "@/components/layout/Header";
import { Footer } from "@/components/layout/Footer";
import { StockAssistant } from "@/components/assistant/StockAssistant";

export const metadata: Metadata = {
  title: "SmartStock AI — Financial Intelligence & Virtual Trading Platform",
  description: "Production-oriented financial market intelligence, explainable AI analytics, historical backtesting, and virtual trading platform.",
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
          defaultTheme="dark"
          enableSystem
          disableTransitionOnChange
        >
          <AuthProvider>
            <a href="#main-content" className="skip-link">Skip to main content</a>
            <Header />
            <main id="main-content" tabIndex={-1} className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-8">
              {children}
            </main>
            <Footer />
            <StockAssistant />
          </AuthProvider>
        </ThemeProvider>
      </body>
    </html>
  );
}

```
## frontend/components/layout/Footer.tsx

```tsx
import React from "react";
import { ShieldAlert, Info } from "lucide-react";

export function Footer() {
  return (
    <footer className="w-full border-t border-border bg-surface-secondary text-txt-muted text-xs py-8">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex flex-col gap-6">
        
        {/* Mandatory Regulatory & Risk Disclaimer */}
        <div className="p-4 rounded-xl bg-surface-card border border-border flex items-start gap-3 text-txt-secondary leading-relaxed">
          <ShieldAlert className="w-5 h-5 text-warning shrink-0 mt-0.5" />
          <div className="flex flex-col gap-1 text-[11px]">
            <span className="font-bold text-txt-primary uppercase tracking-wider">Product Positioning & Risk Disclaimer</span>
            <p>
              SmartStock AI is a financial market intelligence, education, stock analysis, and virtual trading platform.
              SmartStock AI is <strong>not</strong> a stock exchange, registered broker, investment adviser, or licensed financial planner.
              All trading features provided on this environment are strictly <strong>simulated virtual trades</strong> using demo wallet allocations (₹500.00 demo balance) and do not connect to real stock market exchanges or real funds.
              AI-generated predictions are probabilistic statistical estimates for education and backtesting purposes only and carry no guaranteed financial return.
            </p>
          </div>
        </div>

        {/* Copyright & Links */}
        <div className="flex flex-col sm:flex-row items-center justify-between gap-4 pt-4 border-t border-border/50 text-[11px]">
          <p>© {new Date().getFullYear()} SmartStock AI Platform. Production-Ready Financial Intelligence System.</p>
          <div className="flex items-center gap-6">
            <span className="hover:text-txt-primary cursor-pointer transition-colors">Privacy Policy</span>
            <span className="hover:text-txt-primary cursor-pointer transition-colors">Terms of Service</span>
            <span className="hover:text-txt-primary cursor-pointer transition-colors">Risk Disclaimer</span>
            <span className="hover:text-txt-primary cursor-pointer transition-colors font-mono">v1.0.0-M1</span>
          </div>
        </div>

      </div>
    </footer>
  );
}

```
## frontend/components/layout/Header.tsx

```tsx
"use client";

import { API_BASE_URL } from "@/lib/api-config";

import React, { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { TrendingUp, Sparkles, Wallet, User as UserIcon, LogOut, ChevronDown, Layers, History, ShieldCheck } from "lucide-react";
import { ThemeToggle } from "@/components/theme/ThemeToggle";
import { useAuth } from "@/lib/auth-context";

export function Header() {
  const { user, logout } = useAuth();
  const pathname = usePathname();
  const userMenuRef = useRef<HTMLDivElement>(null);
  const [backendStatus, setBackendStatus] = useState<"checking" | "online" | "offline">("checking");
  const [userDropdownOpen, setUserDropdownOpen] = useState(false);

  useEffect(() => {
    setUserDropdownOpen(false);
  }, [pathname]);

  useEffect(() => {
    const dismiss = (event: PointerEvent) => {
      if (!userMenuRef.current?.contains(event.target as Node)) setUserDropdownOpen(false);
    };
    const escape = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setUserDropdownOpen(false);
        userMenuRef.current?.querySelector("button")?.focus();
      }
    };
    if (userDropdownOpen) {
      document.addEventListener("pointerdown", dismiss);
      document.addEventListener("keydown", escape);
    }
    return () => {
      document.removeEventListener("pointerdown", dismiss);
      document.removeEventListener("keydown", escape);
    };
  }, [userDropdownOpen]);

  useEffect(() => {
    const checkApi = async () => {
      try {
        const res = await fetch(`${API_BASE_URL}/api/v1/health`, { cache: "no-store" });
        if (res.ok) {
          setBackendStatus("online");
        } else {
          setBackendStatus("offline");
        }
      } catch {
        setBackendStatus("offline");
      }
    };
    checkApi();
    const interval = setInterval(checkApi, 15000);
    return () => clearInterval(interval);
  }, []);

  return (
    <header className="sticky top-0 z-50 w-full border-b border-border bg-surface-main/90 backdrop-blur-md">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 min-h-16 py-3 flex flex-wrap gap-3 items-center justify-between">
        
        {/* Brand Logo & Identity */}
        <Link href="/" className="flex items-center gap-3 group">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-brand-deep via-brand-primary to-ai-violet flex items-center justify-center shadow-lg shadow-brand-primary/20 group-hover:scale-105 transition-transform duration-200">
            <TrendingUp className="w-5 h-5 text-white" />
          </div>
          <div className="flex flex-col">
            <div className="flex items-center gap-1.5">
              <span className="font-bold text-lg tracking-tight text-txt-primary">SmartStock</span>
              <span className="text-xs font-semibold px-1.5 py-0.5 rounded bg-ai-violet/20 text-ai-light border border-ai-violet/30 flex items-center gap-1">
                <Sparkles className="w-3 h-3" /> AI
              </span>
            </div>
            <span className="text-[10px] uppercase tracking-wider font-semibold text-txt-muted">Financial Intelligence</span>
          </div>
        </Link>

        {/* Navigation Links */}
        <nav aria-label="Main navigation" className="order-last w-full flex items-center gap-5 overflow-x-auto whitespace-nowrap py-2 text-sm font-medium text-txt-secondary">
          <Link href="/" aria-current={pathname === "/" ? "page" : undefined} className="hover:text-txt-primary transition-colors aria-[current=page]:text-brand-bright">
            Dashboard
          </Link>
          <Link href="/stocks" aria-current={pathname === "/stocks" ? "page" : undefined} className="hover:text-txt-primary transition-colors aria-[current=page]:text-brand-bright">
            Explore Stocks
          </Link>
          <Link href="/compare" aria-current={pathname === "/compare" ? "page" : undefined} className="hover:text-txt-primary transition-colors aria-[current=page]:text-brand-bright">
            Compare Stocks
          </Link>
          {user && (
            <>
              <Link href="/portfolio" aria-current={pathname === "/portfolio" ? "page" : undefined} className="hover:text-txt-primary transition-colors aria-[current=page]:text-brand-bright">
                Portfolio
              </Link>
              <Link href="/backtesting" aria-current={pathname === "/backtesting" ? "page" : undefined} className="hover:text-txt-primary transition-colors aria-[current=page]:text-brand-bright">
                Backtesting Lab
              </Link>
              <Link href="/wallet" aria-current={pathname === "/wallet" ? "page" : undefined} className="hover:text-txt-primary transition-colors aria-[current=page]:text-brand-bright">
                Wallet Ledger
              </Link>
              <Link href="/onboarding" aria-current={pathname === "/onboarding" ? "page" : undefined} className="hover:text-txt-primary transition-colors aria-[current=page]:text-brand-bright">
                Onboarding
              </Link>
              <Link href="/profile" aria-current={pathname === "/profile" ? "page" : undefined} className="hover:text-txt-primary transition-colors aria-[current=page]:text-brand-bright">
                Profile
              </Link>
              {user.is_admin && (
                <Link href="/admin" className="text-ai-light font-bold flex items-center gap-1 hover:text-white px-2 py-0.5 rounded bg-ai-violet/20 border border-ai-violet/30 transition-colors">
                  <ShieldCheck className="w-3.5 h-3.5 text-ai-light" /> Admin Panel
                </Link>
              )}
            </>
          )}
        </nav>

        {/* Right Action Bar */}
        <div className="flex items-center gap-4">
          
          {/* Authenticated User Demo Wallet Balance Link */}
          {user ? (
            <Link
              href="/wallet"
              className="hidden sm:flex items-center gap-2 px-3 py-1.5 rounded-lg bg-surface-card border border-border hover:border-brand-primary transition-colors"
            >
              <Wallet className="w-4 h-4 text-financial-profit" />
              <div className="flex flex-col">
                <span className="text-[10px] uppercase font-bold text-txt-muted">Demo Balance</span>
                <span className="text-xs font-bold text-financial-profit font-numeric">
                  ₹{(user.wallet_balance_paise / 100).toFixed(2)}
                </span>
              </div>
              <span className="text-[9px] uppercase font-semibold px-1.5 py-0.5 rounded bg-brand-primary/10 text-brand-bright border border-brand-primary/20">VIRTUAL</span>
            </Link>
          ) : (
            <div className="hidden sm:flex items-center gap-2 px-3 py-1.5 rounded-lg bg-surface-card border border-border">
              <Wallet className="w-4 h-4 text-brand-bright" />
              <div className="flex flex-col">
                <span className="text-[10px] uppercase font-bold text-txt-muted">Sign Up Bonus</span>
                <span className="text-xs font-bold text-brand-bright font-numeric">₹500.00 Free Demo</span>
              </div>
            </div>
          )}

          {/* System API Status */}
          <div className="hidden lg:flex items-center gap-2 px-2.5 py-1 rounded-full bg-surface-card border border-border text-xs font-medium">
            <span className="relative flex h-2 w-2">
              <span
                className={`animate-ping absolute inline-flex h-full w-full rounded-full opacity-75 ${
                  backendStatus === "online"
                    ? "bg-financial-profit"
                    : backendStatus === "offline"
                    ? "bg-financial-loss"
                    : "bg-financial-warning"
                }`}
              />
              <span
                className={`relative inline-flex rounded-full h-2 w-2 ${
                  backendStatus === "online"
                    ? "bg-financial-profit"
                    : backendStatus === "offline"
                    ? "bg-financial-loss"
                    : "bg-financial-warning"
                }`}
              />
            </span>
            <span className="text-txt-secondary text-[11px] font-semibold uppercase tracking-wider">
              {backendStatus === "online" ? "API Online" : backendStatus === "offline" ? "API Offline" : "Checking"}
            </span>
          </div>

          {/* Theme Switcher */}
          <ThemeToggle />

          {/* User Auth Buttons or Profile Menu */}
          {user ? (
            <div className="relative" ref={userMenuRef}>
              <button
                aria-expanded={userDropdownOpen}
                aria-controls="user-navigation"
                aria-label="Account navigation"
                onClick={() => setUserDropdownOpen(!userDropdownOpen)}
                className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-surface-card border border-border hover:border-brand-primary transition-colors text-xs font-medium text-txt-primary"
              >
                <div className="w-6 h-6 rounded-full bg-brand-primary/20 text-brand-bright flex items-center justify-center font-bold">
                  {user.full_name?.[0]?.toUpperCase() || "U"}
                </div>
                <span className="max-w-[100px] truncate">{user.full_name}</span>
                <ChevronDown className="w-3.5 h-3.5 text-txt-muted" />
              </button>

              {userDropdownOpen && (
                <div id="user-navigation" className="absolute right-0 mt-2 w-52 rounded-xl bg-surface-card border border-border shadow-xl p-2 flex flex-col gap-1 z-50">
                  <div className="px-3 py-2 border-b border-border/50 flex flex-col">
                    <span className="text-xs font-bold text-txt-primary truncate">{user.full_name}</span>
                    <span className="text-[10px] text-txt-muted truncate">{user.email}</span>
                  </div>
                  <Link
                    href="/portfolio"
                    onClick={() => setUserDropdownOpen(false)}
                    className="px-3 py-2 rounded-lg text-xs font-medium text-txt-secondary hover:text-txt-primary hover:bg-surface-elevated flex items-center gap-2 transition-colors"
                  >
                    <Layers className="w-3.5 h-3.5" /> Virtual Portfolio
                  </Link>
                  <Link
                    href="/wallet"
                    onClick={() => setUserDropdownOpen(false)}
                    className="px-3 py-2 rounded-lg text-xs font-medium text-txt-secondary hover:text-txt-primary hover:bg-surface-elevated flex items-center gap-2 transition-colors"
                  >
                    <History className="w-3.5 h-3.5" /> Wallet Ledger
                  </Link>
                  <Link
                    href="/profile"
                    onClick={() => setUserDropdownOpen(false)}
                    className="px-3 py-2 rounded-lg text-xs font-medium text-txt-secondary hover:text-txt-primary hover:bg-surface-elevated flex items-center gap-2 transition-colors"
                  >
                    <UserIcon className="w-3.5 h-3.5" /> Profile & Settings
                  </Link>
                  {user.is_admin && (
                    <Link
                      href="/admin"
                      onClick={() => setUserDropdownOpen(false)}
                      className="px-3 py-2 rounded-lg text-xs font-bold text-ai-light hover:bg-ai-violet/20 flex items-center gap-2 transition-colors"
                    >
                      <ShieldCheck className="w-3.5 h-3.5 text-ai-violet" /> Admin Control Panel
                    </Link>
                  )}
                  <button
                    onClick={() => {
                      setUserDropdownOpen(false);
                      logout();
                    }}
                    className="px-3 py-2 rounded-lg text-xs font-medium text-financial-loss hover:bg-financial-loss/10 flex items-center gap-2 transition-colors w-full text-left"
                  >
                    <LogOut className="w-3.5 h-3.5" /> Log Out
                  </button>
                </div>
              )}
            </div>
          ) : (
            <div className="flex items-center gap-2">
              <Link
                href="/login"
                className="px-3 py-1.5 rounded-lg text-xs font-semibold text-txt-secondary hover:text-txt-primary transition-colors"
              >
                Log In
              </Link>
              <Link
                href="/register"
                className="px-3.5 py-1.5 rounded-lg text-xs font-bold bg-brand-primary text-white hover:bg-brand-bright shadow-md shadow-brand-primary/20 transition-all"
              >
                Get Started
              </Link>
            </div>
          )}

        </div>

      </div>
    </header>
  );
}

```
