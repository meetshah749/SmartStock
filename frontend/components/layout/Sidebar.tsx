"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { adminNavigation, isActiveRoute, navigation } from "@/lib/navigation";
import { useAuth } from "@/lib/auth-context";

export function Sidebar({ onNavigate }: { onNavigate?: () => void }) {
  const pathname = usePathname();
  const { user } = useAuth();
  return (
    <div className="flex h-full flex-col bg-surface-secondary">
      <Link
        href="/"
        onClick={onNavigate}
        className="flex h-16 shrink-0 items-center border-b border-border px-5 text-base font-semibold tracking-tight"
      >
        SmartStock{" "}
        <span className="ml-1.5 text-xs font-medium text-txt-muted">AI</span>
      </Link>
      <nav
        aria-label="Main navigation"
        className="flex-1 space-y-6 overflow-y-auto px-3 py-6"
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
      <div className="border-t border-border p-5 text-xs leading-relaxed text-txt-muted">
        <p className="font-medium text-txt-secondary">
          Practice with perspective
        </p>
        <p className="mt-1">
          All trades are simulated.
          <br />
          No real funds are used.
        </p>
      </div>
    </div>
  );
}
