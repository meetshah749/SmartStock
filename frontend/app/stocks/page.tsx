"use client";

import React, { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { TrendingUp, TrendingDown, ArrowUpRight, Scale } from "lucide-react";
import { DiscoveryOverview } from "@/components/market/DiscoveryOverview";
import { PageHeader } from "@/components/ui/Workspace";
import { MarketIndicesBar } from "@/components/market/MarketIndicesBar";
import { DataState } from "@/components/ui/DataState";
import { useMarketDirectory, useMarketSync, marketScroll, saveMarketScroll } from "@/lib/market-store";
import type { MarketRecord } from "@/lib/market-cache";
import { useAuth } from "@/lib/auth-context";
import { formatMarketPrice } from "@/lib/market-client";

const StockCard = React.memo(function StockCard({ s, stale }: { s: MarketRecord; stale: boolean }) {
  const isPositive = (s.change_percent ?? 0) >= 0;
  return <tr data-market-symbol={s.symbol} className="group border-b border-border last:border-0 hover:bg-surface-main">
    <td className="py-4"><Link prefetch={false} href={`/stocks/${encodeURIComponent(s.symbol)}`} className="inline-flex items-center gap-2 text-sm font-semibold text-txt-primary hover:text-brand-bright">{s.symbol}<ArrowUpRight className="h-3.5 w-3.5 text-txt-muted" /></Link><span className="mt-1 block max-w-[150px] truncate text-xs text-txt-muted sm:max-w-[240px]" title={s.company_name}>{s.company_name}</span><span className="mt-1 block text-xs text-txt-muted md:hidden">{stale ? "Stale snapshot" : s.data_status || "Open for quote"}</span></td>
    <td className="hidden py-4 text-txt-secondary lg:table-cell">{s.sector}<span className="mt-1 block text-xs text-txt-muted">{(s.listing_exchanges || [s.exchange]).join(" / ")}</span></td>
    <td className="py-4 text-right font-numeric font-medium">{typeof s.price === "number" ? formatMarketPrice(s.price, s.currency || "INR") : <span className="text-xs font-normal text-txt-muted">Open to view</span>}</td>
    <td className="py-4 text-right font-numeric"><span className={`inline-flex items-center gap-1 ${typeof s.change_percent !== "number" ? "text-txt-muted" : isPositive ? "text-financial-profit" : "text-financial-loss"}`}>{typeof s.change_percent === "number" ? <>{isPositive ? <TrendingUp className="hidden h-3.5 w-3.5 sm:block" /> : <TrendingDown className="hidden h-3.5 w-3.5 sm:block" />}{isPositive ? "+" : ""}{s.change_percent.toFixed(2)}%</> : <span className="text-xs">—</span>}</span></td>
    <td className="hidden py-4 text-right text-xs text-txt-muted md:table-cell"><span>{stale ? "Stale snapshot" : s.data_status || "Not loaded"}</span>{s.timestamp && <time className="mt-1 block" dateTime={s.timestamp}>{new Date(s.timestamp).toLocaleString("en-IN", { timeZone: "Asia/Kolkata", day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit" })} IST</time>}</td>
  </tr>;
});

export default function ExploreStocksPage() {
  const { user } = useAuth();
  const [filterExchange, setFilterExchange] = useState("ALL");
  const [query, setQuery] = useState("");
  const [debouncedQuery, setDebouncedQuery] = useState("");
  const [sort, setSort] = useState("symbol");
  const sentinel = useRef<HTMLDivElement>(null);
  const grid = useRef<HTMLDivElement>(null);
  const [visibleSymbols, setVisibleSymbols] = useState<string[]>([]);
  useEffect(() => { const timer = setTimeout(() => setDebouncedQuery(query), 250); return () => clearTimeout(timer); }, [query]);
  const key = new URLSearchParams({ q: debouncedQuery, exchange: filterExchange, sort }).toString();
  const { pages, loading, pending, error, retry, loadNext, prefetchNext } = useMarketDirectory(key);
  const filteredStocks = [...new Map(pages.flatMap(page => page.records).map(row => [row.instrument_id, row])).values()];
  const symbolsKey = filteredStocks.map(row => row.symbol).join(",");
  const sync = useMarketSync(visibleSymbols.length ? visibleSymbols : filteredStocks.slice(0, 10).map(row => row.symbol));
  const nextCursor = pages.at(-1)?.next_cursor;
  useEffect(() => {
    const target = sentinel.current;
    if (!target || !nextCursor || error || pending) return;
    const observer = new IntersectionObserver(entries => { if (entries.some(entry => entry.isIntersecting)) void loadNext(); }, { rootMargin: "50px" });
    const prefetcher = new IntersectionObserver(entries => { if (entries.some(entry => entry.isIntersecting)) void prefetchNext(); }, { rootMargin: "450px" });
    observer.observe(target);
    prefetcher.observe(target);
    return () => { observer.disconnect(); prefetcher.disconnect(); };
  }, [nextCursor, error, pending, loadNext, prefetchNext]);
  useEffect(() => {
    const visible = new Set<string>();
    let timer: ReturnType<typeof setTimeout>;
    const observer = new IntersectionObserver(entries => {
      for (const entry of entries) {
        const symbol = (entry.target as HTMLElement).dataset.marketSymbol!;
        if (entry.isIntersecting) visible.add(symbol); else visible.delete(symbol);
      }
      clearTimeout(timer);
      timer = setTimeout(() => setVisibleSymbols([...visible].sort().slice(0, 100)), 300);
    }, { rootMargin: "300px" });
    grid.current?.querySelectorAll("[data-market-symbol]").forEach(element => observer.observe(element));
    return () => { clearTimeout(timer); observer.disconnect(); };
  }, [symbolsKey]);
  useEffect(() => {
    const position = marketScroll(key);
    let restoring = true;
    let secondFrame = 0;
    const frame = requestAnimationFrame(() => {
      secondFrame = requestAnimationFrame(() => {
        if (position) window.scrollTo(0, position);
        restoring = false;
      });
    });
    // Next resets scroll during navigation. Do not record that reset as the
    // user's last directory position, or race it while restoring a cached list.
    const save = () => { if (!restoring && window.location.pathname === "/stocks") saveMarketScroll(key, window.scrollY); };
    const beforeNavigate = (event: MouseEvent) => {
      const link = event.target instanceof Element ? event.target.closest("a") : null;
      if (link && new URL(link.href).pathname !== "/stocks") saveMarketScroll(key, window.scrollY);
    };
    window.addEventListener("scroll", save, { passive: true });
    document.addEventListener("click", beforeNavigate, true);
    return () => {
      cancelAnimationFrame(frame); cancelAnimationFrame(secondFrame);
      window.removeEventListener("scroll", save);
      document.removeEventListener("click", beforeNavigate, true);
    };
  }, [key]);

  return (
    <div className="space-y-6">

      <PageHeader title="Markets" description="Find a company. Check its price. Open its research." action={<Link href="/compare" className="secondary-button"><Scale className="h-4 w-4" />Compare stocks</Link>} />
      <MarketIndicesBar compact />
      <details className="border-b border-border pb-3">
        <summary className="cursor-pointer text-sm font-medium text-txt-secondary">Movers &amp; sectors <span className="ml-2 text-xs font-normal text-txt-muted">Tracked sample</span></summary>
        <div className="mt-4"><DiscoveryOverview /></div>
      </details>
      <section aria-labelledby="companies-heading" className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 id="companies-heading" className="section-heading">Companies <span className="ml-2 text-sm font-normal text-txt-muted">{pages[0]?.total ?? 0}</span></h2>
          <div className="flex flex-wrap gap-3">
            <label className="sr-only" htmlFor="market-filter">Filter directory</label>
            <input id="market-filter" aria-label="Filter directory" placeholder="Find a company or symbol" value={query} onChange={event => setQuery(event.target.value)} className="workspace-field w-full sm:w-64" />
            <label className="sr-only" htmlFor="market-sort">Sort directory</label>
            <select id="market-sort" aria-label="Sort directory" value={sort} onChange={event => setSort(event.target.value)} className="rounded-lg border border-border bg-surface-card px-3 py-2 text-sm"><option value="symbol">Sort: symbol</option><option value="company_name">Sort: company</option><option value="sector">Sort: sector</option></select>
          </div>
        </div>
      {/* Filter Tabs & Catalog */}
      <div className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            {["ALL", "NSE", "BSE"].map((ex) => (
              <button
                key={ex}
                onClick={() => setFilterExchange(ex)}
                aria-pressed={filterExchange === ex}
                className={`px-4 py-1.5 rounded-lg text-xs font-bold transition-all ${
                  filterExchange === ex
                    ? "bg-surface-elevated text-brand-bright border border-border"
                    : "bg-surface-card text-txt-muted hover:text-txt-primary border border-border"
                }`}
              >
                {ex === "ALL" ? "All exchanges" : ex}
              </button>
            ))}
          </div>

          <span className="text-xs text-txt-muted">
            {filteredStocks.length} loaded
          </span>
        </div>

        {/* Stock Grid */}
        {loading && !filteredStocks.length ? (
          <DataState loading title="Loading stock directory…" />
        ) : error && !filteredStocks.length ? (
          <DataState title="Stock directory unavailable" description={error} onRetry={() => void retry()} />
        ) : filteredStocks.length === 0 ? (
          <DataState title="No companies available" description="No directory entries match this exchange. Try another market or search by company." />
        ) : (
          <div>
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2 text-xs text-txt-muted">
            <p role="status">{user ? sync.status : "Browse companies below. Sign in to connect your quote feed."}</p>
            {!user && <Link href="/login" className="font-medium text-brand-bright hover:underline">Sign in for quotes</Link>}
          </div>
          {error && <p role="alert" className="mb-4 text-sm text-txt-muted">{error} <button onClick={() => void retry()}>Retry directory</button></p>}
          <div ref={grid} className="workspace-panel table-scroll p-4 sm:px-5" role="region" aria-label="Company directory" tabIndex={0}><table className="w-full text-left"><thead><tr className="border-b border-border"><th className="pb-3">Company</th><th className="hidden pb-3 lg:table-cell">Sector / exchange</th><th className="pb-3 text-right">Last price</th><th className="pb-3 text-right">Day change</th><th className="hidden pb-3 text-right md:table-cell">Quote status</th></tr></thead><tbody>
            {filteredStocks.map(s => <StockCard key={s.instrument_id} s={s} stale={!!s.timestamp && (sync.status !== "Live" || !sync.checkedAt || sync.checkedAt - Date.parse(s.timestamp) > 60000)} />)}
          </tbody></table></div>
          <div ref={sentinel} className="py-5 text-center text-xs text-txt-muted">
            {nextCursor && <button disabled={pending} onClick={() => void loadNext()}>{pending ? "Loading more companies..." : "Load more companies"}</button>}
          </div></div>
        )}
      </div>
      </section>
    </div>
  );
}
