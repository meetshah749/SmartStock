"use client";
import Link from "next/link";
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
        className="flex h-[72px] shrink-0 items-center gap-1.5 px-6 text-[19px] font-semibold tracking-tight text-txt-primary"
      >
        SmartStock <span className="text-xs font-normal tracking-normal text-txt-muted">AI</span>
      </Link>
      <nav
        aria-label="Main navigation"
        className="flex-1 space-y-5 overflow-y-auto px-4 py-2"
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
      <div className="mx-6 mb-6 border-t border-border pt-4 text-xs leading-relaxed text-txt-muted">
        <p>Private research.</p><p>Virtual trading only.</p>
      </div>
    </div>
  );
}
