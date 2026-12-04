import Link from "next/link";
import { ArrowUpRight, BriefcaseBusiness, FlaskConical, Search, SlidersHorizontal, Compass } from "lucide-react";
import { MarketIndicesBar } from "@/components/market/MarketIndicesBar";
import { MarketNewsFeed } from "@/components/market/MarketNewsFeed";
import { DiscoveryOverview } from "@/components/market/DiscoveryOverview";
import { PreferredWorkspace } from "@/components/market/PreferredWorkspace";
import { OverviewMarketChart, OverviewAccount, OverviewWatchlist, ResearchDesk } from "@/components/market/OverviewWorkspace";
import { PageHeader, ResponsiveDisclosure } from "@/components/ui/Workspace";
import { ResearchShortlist } from "@/components/market/SmartStockAssessment";

const tasks = [
  { href: "/stocks", icon: Search, title: "Research a stock", detail: "Go beyond the price. Explore companies and technical indicators.", number: "01" },
  { href: "/portfolio", icon: BriefcaseBusiness, title: "Review your portfolio", detail: "A clearer view of your simulated holdings, costs and cash.", number: "02" },
  { href: "/backtesting", icon: FlaskConical, title: "Test a strategy", detail: "Turn an idea into rules. See how the assumptions play out.", number: "03" },
];

export default function HomePage() {
  return <div className="space-y-6 sm:space-y-8">
    <PreferredWorkspace />
    <PageHeader title="Overview" description="Your account, the market, and your next decision." action={<Link href="/stocks" className="secondary-button"><Compass className="h-4 w-4" />Explore markets<ArrowUpRight className="h-4 w-4" /></Link>} />
    <OverviewAccount />
    <ResearchShortlist />
    <MarketIndicesBar />
    <div className="grid min-w-0 items-start gap-6 xl:grid-cols-[minmax(0,1fr)_320px]">
      <OverviewMarketChart />
      <aside aria-label="Your workspace at a glance" className="grid min-w-0 gap-6 md:grid-cols-2 xl:grid-cols-1"><OverviewWatchlist /><div className="hidden md:block"><ResearchDesk /></div></aside>
    </div>
    <nav aria-label="Research shortcuts" className="flex flex-wrap items-center gap-x-6 gap-y-3 border-y border-border py-4">{tasks.map(({ href, icon: Icon, title }) => <Link key={href} href={href} className="workspace-link"><Icon className="h-4 w-4" />{title}<ArrowUpRight className="h-3.5 w-3.5" /></Link>)}<Link href="/screener" className="workspace-link"><SlidersHorizontal className="h-4 w-4" />Discover companies</Link></nav>
    <div className="grid min-w-0 items-start gap-6 xl:grid-cols-2"><ResponsiveDisclosure title="Tracked market movers" description="A disclosed sample, with source coverage"><DiscoveryOverview /></ResponsiveDisclosure><ResponsiveDisclosure title="News & research" description="Your authorized source imports"><MarketNewsFeed /></ResponsiveDisclosure></div>
  </div>;
}
