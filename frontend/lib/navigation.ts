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
