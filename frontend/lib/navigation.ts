import {
  Bookmark,
  Bell,
  Filter,
  BriefcaseBusiness,
  CircleUserRound,
  FlaskConical,
  Globe2,
  LayoutDashboard,
  ShieldCheck,
  Wallet,
  FileText,
} from "lucide-react";

export const navigation = [
  {
    label: "General",
    items: [
      { href: "/", label: "Overview", icon: LayoutDashboard },
      { href: "/stocks", label: "Markets", icon: Globe2 },
      { href: "/watchlists", label: "Watchlist", icon: Bookmark },
      { href: "/screener", label: "Discover", icon: Filter },
    ],
  },
  {
    label: "Investments",
    items: [
      { href: "/portfolio", label: "Portfolio", icon: BriefcaseBusiness },
      { href: "/wallet", label: "Cash & activity", icon: Wallet },
    ],
  },
  {
    label: "Research",
    items: [
      { href: "/backtesting", label: "Strategy Lab", icon: FlaskConical },
      { href: "/reports", label: "News & research", icon: FileText },
    ],
  },
  {
    label: "Account",
    items: [
      { href: "/alerts", label: "Notifications", icon: Bell },
      { href: "/profile", label: "Settings", icon: CircleUserRound },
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

export function routeTitle(pathname: string) {
  if (pathname.startsWith("/stocks/")) return decodeURIComponent(pathname.split("/")[2]);
  return navigation.flatMap(group => group.items).find(item => item.href === pathname)?.label
    || ({ "/compare": "Compare stocks", "/onboarding": "Investment profile", "/admin": "Administration" } as Record<string, string>)[pathname]
    || "Workspace";
}
