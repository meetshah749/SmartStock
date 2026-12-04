# Current Next.js App Router map

All UI routes below share `frontend/app/layout.tsx` -> `AppShell`. No frontend `src/` directory or separate router configuration exists. `/api/v1/[...path]` is the same-origin backend HTTP proxy, not a product page. Proposed labels must map to these existing routes; absence of an AI Insights/news/risk standalone route is not permission to fabricate one.

| Route | Entry file | Current page purpose |
| --- | --- | --- |
| `/admin` | `frontend/app/admin/page.tsx` | Role-gated administration and wallet/user controls. |
| `/alerts` | `frontend/app/alerts/page.tsx` | Owned price/volume/technical alert rules and evaluation history. |
| `/backtesting` | `frontend/app/backtesting/page.tsx` | Saved strategy library/import/export, strategy setup, simulation execution, results and saved runs. |
| `/compare` | `frontend/app/compare/page.tsx` | Two-company comparison using existing sourced metrics and clearly labelled heuristic strength. |
| `/forgot-password` | `frontend/app/forgot-password/page.tsx` | Password-reset request. |
| `/login` | `frontend/app/login/page.tsx` | Session login and recovery links. |
| `/onboarding` | `frontend/app/onboarding/page.tsx` | Investment profile and risk inputs. |
| `/` | `frontend/app/page.tsx` | Overview: indices, source-history Market pulse, paper-account cash, company research, research-desk shortcuts, three task cards, tracked discovery sample and owned news imports. |
| `/portfolio` | `frontend/app/portfolio/page.tsx` | Paper holdings, valuation/P&L, allocation, risk scenarios, observed performance, virtual order book and preserved-history reset. |
| `/profile` | `frontend/app/profile/page.tsx` | Profile, research preferences, notifications and account/security settings. |
| `/register` | `frontend/app/register/page.tsx` | Registration, password and consent fields. |
| `/reports` | `frontend/app/reports/page.tsx` | Owned research/portfolio/risk reports with source snapshots and JSON/CSV/PDF export. |
| `/reset-password` | `frontend/app/reset-password/page.tsx` | New password and recovery token submission. |
| `/screener` | `frontend/app/screener/page.tsx` | Saved combined filters and screened-company results. |
| `/stocks/[symbol]` | `frontend/app/stocks/[symbol]/page.tsx` | Company quote/history, technical signals and chart controls, virtual buy/sell, fundamentals, statements/shareholding/news/imports and validated-model availability. |
| `/stocks` | `frontend/app/stocks/page.tsx` | Markets: ten-record cursor pages, automatic prefetch/infinite scrolling, full-directory filtering/sorting and viewport quote synchronization with persistent cache. |
| `/verify-email` | `frontend/app/verify-email/page.tsx` | Email verification and resend actions. |
| `/wallet` | `frontend/app/wallet/page.tsx` | Virtual cash and immutable transaction/ledger presentation. |
| `/watchlists` | `frontend/app/watchlists/page.tsx` | Owned watchlists and instrument management. |

Navigation definition (full source):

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
