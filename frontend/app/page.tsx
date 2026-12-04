import Link from "next/link";
import {
  ArrowUpRight,
  BriefcaseBusiness,
  FlaskConical,
  Search,
} from "lucide-react";
import { MarketIndicesBar } from "@/components/market/MarketIndicesBar";
import { StockSearch } from "@/components/market/StockSearch";
import { MarketNewsFeed } from "@/components/market/MarketNewsFeed";
import { DiscoveryOverview } from "@/components/market/DiscoveryOverview";
import { PreferredWorkspace } from "@/components/market/PreferredWorkspace";

const tasks = [
  {
    href: "/stocks",
    icon: Search,
    title: "Research a stock",
    detail: "Explore companies, prices and technical indicators.",
  },
  {
    href: "/portfolio",
    icon: BriefcaseBusiness,
    title: "Review your portfolio",
    detail: "Check simulated holdings, returns and cash.",
  },
  {
    href: "/backtesting",
    icon: FlaskConical,
    title: "Test a strategy",
    detail: "Define rules and inspect historical results.",
  },
];

export default function HomePage() {
  return (
    <div className="space-y-8">
      <PreferredWorkspace />
      <div>
        <p className="eyebrow mb-2">Your workspace</p>
        <h1 className="text-2xl font-semibold tracking-tight">Overview</h1>
        <p className="mt-2 text-sm text-txt-secondary">
          Research companies. Understand your portfolio. Put ideas to the test.
        </p>
      </div>
      <MarketIndicesBar />
      <section aria-labelledby="research-heading" className="space-y-4 py-2">
        <div>
          <h2
            id="research-heading"
            className="text-lg font-semibold tracking-tight"
          >
            Research a company
          </h2>
          <p className="mt-1 text-sm text-txt-muted">
            Start with a company name or symbol, then explore its latest
            available data.
          </p>
        </div>
        <StockSearch label="Research a company" />
        <Link
          href="/stocks"
          className="inline-flex items-center gap-1 text-sm text-brand-bright hover:underline"
        >
          Browse the stock directory <ArrowUpRight className="h-4 w-4" />
        </Link>
      </section>
      <section aria-labelledby="next-heading">
        <h2 id="next-heading" className="eyebrow mb-3">
          Continue your research
        </h2>
        <div className="grid divide-y divide-border rounded-md border border-border bg-surface-card md:grid-cols-3 md:divide-x md:divide-y-0">
          {tasks.map(({ href, icon: Icon, title, detail }) => (
            <Link
              key={href}
              href={href}
              className="group flex items-start gap-3 p-5 transition-colors hover:bg-surface-elevated"
            >
              <Icon className="mt-0.5 h-5 w-5 shrink-0 text-txt-muted" />
              <div className="min-w-0 flex-1">
                <h3 className="text-sm font-semibold">{title}</h3>
                <p className="mt-2 text-xs leading-relaxed text-txt-muted">
                  {detail}
                </p>
              </div>
              <ArrowUpRight className="h-4 w-4 shrink-0 text-txt-muted group-hover:text-brand-bright" />
            </Link>
          ))}
        </div>
      </section>
      <MarketNewsFeed />
      <DiscoveryOverview />
    </div>
  );
}
