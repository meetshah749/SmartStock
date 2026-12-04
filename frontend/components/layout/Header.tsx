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
