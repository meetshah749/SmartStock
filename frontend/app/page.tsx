import Link from "next/link";
import { ArrowUpRight, BriefcaseBusiness, FlaskConical, Search, SlidersHorizontal, Compass } from "lucide-react";
import { MarketIndicesBar } from "@/components/market/MarketIndicesBar";
import { StockSearch } from "@/components/market/StockSearch";
import { MarketNewsFeed } from "@/components/market/MarketNewsFeed";
import { DiscoveryOverview } from "@/components/market/DiscoveryOverview";
import { PreferredWorkspace } from "@/components/market/PreferredWorkspace";
import { OverviewMarketChart, OverviewAccount, ResearchDesk } from "@/components/market/OverviewWorkspace";

const tasks = [
  { href: "/stocks", icon: Search, title: "Research a stock", detail: "Go beyond the price. Explore companies and technical indicators.", number: "01" },
  { href: "/portfolio", icon: BriefcaseBusiness, title: "Review your portfolio", detail: "A clearer view of your simulated holdings, costs and cash.", number: "02" },
  { href: "/backtesting", icon: FlaskConical, title: "Test a strategy", detail: "Turn an idea into rules. See how the assumptions play out.", number: "03" },
];

export default function HomePage() {
  return <div className="space-y-7">
    <PreferredWorkspace />
    <div className="flex flex-wrap items-end justify-between gap-5">
      <div><p className="eyebrow mb-2 flex items-center gap-2"><span className="h-1.5 w-1.5 rounded-full bg-brand-bright" />THE BIG PICTURE</p><h1 className="text-3xl font-semibold tracking-tight sm:text-4xl">Overview</h1><p className="mt-2 text-sm text-txt-secondary">A little perspective. A more informed next move.</p></div>
      <Link href="/stocks" className="workspace-button"><Compass className="h-4 w-4" />Explore markets<ArrowUpRight className="h-4 w-4" /></Link>
    </div>
    <MarketIndicesBar />
    <div className="grid items-start gap-6 xl:grid-cols-[minmax(0,1fr)_310px]">
      <div className="min-w-0 space-y-6">
        <OverviewMarketChart />
        <section aria-labelledby="research-heading" className="workspace-panel px-5 py-5 sm:px-6">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-3"><div><h2 id="research-heading" className="workspace-heading">Research a company</h2><p className="mt-1 text-xs text-txt-muted">The next good question starts here.</p></div><Link href="/screener" className="workspace-link"><SlidersHorizontal className="h-3.5 w-3.5" />Open screener</Link></div>
          <StockSearch label="Research a company" />
          <div className="mt-4 flex flex-wrap items-center gap-x-3 gap-y-2 text-[11px]"><span className="text-txt-muted">Explore</span>{[{ name: "Reliance", symbol: "RELIANCE" }, { name: "TCS", symbol: "TCS" }, { name: "HDFC Bank", symbol: "HDFCBANK" }, { name: "Infosys", symbol: "INFY" }].map(item => <Link key={item.symbol} href={`/stocks/${item.symbol}`} className="rounded-md border border-border px-2.5 py-1.5 text-txt-secondary transition-colors hover:border-brand-primary hover:text-brand-bright">{item.name}<ArrowUpRight className="ml-1 inline h-3 w-3" /></Link>)}<Link href="/stocks" className="ml-auto workspace-link">Browse the stock directory<ArrowUpRight className="h-3 w-3" /></Link></div>
        </section>
      </div>
      <aside aria-label="Your workspace at a glance" className="grid gap-6 md:grid-cols-2 xl:grid-cols-1"><OverviewAccount /><ResearchDesk /></aside>
    </div>
    <section aria-labelledby="next-heading"><div className="mb-4 flex items-center justify-between"><h2 id="next-heading" className="workspace-heading">Make room for a better decision.</h2><span className="hidden text-xs text-txt-muted sm:inline">Your workflow, connected.</span></div><div className="grid gap-4 md:grid-cols-3">{tasks.map(({ href, icon: Icon, title, detail, number }) => <Link key={href} href={href} className="workspace-panel group flex flex-col p-5 transition-colors hover:border-brand-primary"><div className="mb-5 flex items-center justify-between"><span className="flex h-10 w-10 items-center justify-center rounded-xl bg-surface-elevated text-brand-bright"><Icon className="h-5 w-5" /></span><span className="font-mono text-xs text-txt-muted">{number}</span></div><h3 className="flex items-center justify-between gap-2 text-sm font-semibold">{title}<ArrowUpRight className="h-4 w-4 text-txt-muted transition-transform group-hover:-translate-y-0.5 group-hover:translate-x-0.5" /></h3><p className="mt-2 text-xs leading-relaxed text-txt-muted">{detail}</p></Link>)}</div></section>
    <div className="grid items-start gap-6 xl:grid-cols-[minmax(0,1fr)_minmax(0,.85fr)]"><DiscoveryOverview /><MarketNewsFeed /></div>
  </div>;
}
