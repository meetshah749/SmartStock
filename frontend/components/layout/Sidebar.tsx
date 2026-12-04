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
