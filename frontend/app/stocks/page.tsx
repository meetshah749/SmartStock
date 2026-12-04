"use client";

import React, { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { TrendingUp, TrendingDown, ArrowUpRight, Database, Globe2 } from "lucide-react";
import { StockSearch } from "@/components/market/StockSearch";
import { MarketIndicesBar } from "@/components/market/MarketIndicesBar";
import { DataState } from "@/components/ui/DataState";
import { useMarketDirectory, useMarketSync, marketScroll, saveMarketScroll } from "@/lib/market-store";
import type { MarketRecord } from "@/lib/market-cache";

const StockCard = React.memo(function StockCard({ s, stale }: { s: MarketRecord; stale: boolean }) {
  const isPositive = (s.change_percent ?? 0) >= 0;
  return (
    <Link
      data-market-symbol={s.symbol}
      prefetch={false}
      href={`/stocks/${s.symbol}`}
      className="p-4 rounded-md bg-surface-card border border-border hover:border-brand-primary transition-colors flex flex-col justify-between gap-4 group"
    >
      <div className="flex items-start justify-between">
        <div>
          <div className="flex items-center gap-2">
            <span className="font-extrabold text-lg text-txt-primary group-hover:text-brand-bright transition-colors">
              {s.symbol}
            </span>
            <span className="text-[10px] uppercase font-bold px-2 py-0.5 rounded bg-surface-elevated border border-border text-txt-muted">
              {(s.listing_exchanges || [s.exchange]).filter(Boolean).join(" / ")}
            </span>
          </div>
          <span className="text-xs text-txt-muted truncate max-w-[180px] block mt-0.5">
            {s.company_name}
          </span>
        </div>

        <ArrowUpRight className="w-5 h-5 text-txt-muted group-hover:text-brand-bright transition-colors" />
      </div>

      <div className="flex items-baseline justify-between pt-2 border-t border-border/50 font-numeric">
        <div className="flex flex-col">
          <span className="text-xs text-txt-muted uppercase font-semibold">Current Price</span>
          {typeof s.price === "number" ? (
            <span className="flex h-7 items-center text-xl font-extrabold text-txt-primary">
              {s.currency === "INR" ? "₹" : "$"}{s.price.toFixed(2)}
            </span>
          ) : (
            <span className="flex h-7 items-center text-[10px] font-semibold text-brand-bright">Open for latest available quote</span>
          )}
        </div>

        <div className="flex flex-col items-end">
          <span className="text-xs text-txt-muted uppercase font-semibold">Session change</span>
          <div
            className={`flex items-center gap-1 text-sm font-bold ${
              (s.change_percent ?? 0) >= 0 ? "text-financial-profit" : "text-financial-loss"
            }`}
          >
            {typeof s.change_percent === "number" ? (
              <>
                {isPositive ? <TrendingUp className="w-4 h-4" /> : <TrendingDown className="w-4 h-4" />}
                <span>{isPositive ? "+" : ""}{s.change_percent}%</span>
              </>
            ) : <span className="text-txt-muted">Quote on open</span>}
          </div>
        </div>
      </div>

      <div className="flex items-center justify-between text-[10px] font-mono text-txt-muted pt-1">
        <span>Sector: {s.sector}</span>
        <span className="px-1.5 py-0.5 rounded bg-financial-warning/10 text-financial-warning border border-financial-warning/20">
          {stale ? "STALE SNAPSHOT" : s.data_status || "QUOTE ON DEMAND"}
        </span>
      </div>
    </Link>
  );
});

export default function ExploreStocksPage() {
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
    <div className="space-y-8">

      {/* Ticker Bar */}
      <MarketIndicesBar />

      {/* Hero Search Header */}
      <div className="flex flex-col items-start gap-3">
        <h1 className="text-2xl font-semibold text-txt-primary tracking-tight">Markets</h1>
        <p className="text-xs sm:text-sm text-txt-muted max-w-xl">
          Browse a broad directory of popular NSE/BSE companies. Use search to find additional exchange-listed shares, including international tickers; open any listing for its latest available quote and history.
        </p>

        <StockSearch />
        <div className="flex flex-wrap justify-center gap-2 text-[10px] text-txt-muted">
          <span className="inline-flex items-center gap-1 rounded-full border border-border bg-surface-card px-2.5 py-1"><Database className="h-3 w-3 text-brand-bright" /> 100+ curated Indian equities</span>
          <span className="inline-flex items-center gap-1 rounded-full border border-border bg-surface-card px-2.5 py-1"><Globe2 className="h-3 w-3 text-ai-light" /> Search provider-supported listings</span>
        </div>
      </div>

      <div className="flex flex-wrap gap-3">
        <label className="text-xs text-txt-muted">Filter directory<input aria-label="Filter directory" value={query} onChange={event => setQuery(event.target.value)} className="ml-2 rounded border border-border bg-surface-card px-3 py-2" /></label>
        <label className="text-xs text-txt-muted">Sort directory<select aria-label="Sort directory" value={sort} onChange={event => setSort(event.target.value)} className="ml-2 rounded border border-border bg-surface-card px-3 py-2"><option value="symbol">Symbol</option><option value="company_name">Company name</option><option value="sector">Sector</option></select></label>
      </div>
      {/* Filter Tabs & Catalog */}
      <div className="space-y-4">
        <div className="flex items-center justify-between border-b border-border pb-4">
          <div className="flex items-center gap-2">
            {["ALL", "NSE", "BSE"].map((ex) => (
              <button
                key={ex}
                onClick={() => setFilterExchange(ex)}
                aria-pressed={filterExchange === ex}
                className={`px-4 py-1.5 rounded-lg text-xs font-bold transition-all ${
                  filterExchange === ex
                    ? "bg-brand-primary text-white shadow-md shadow-brand-primary/20"
                    : "bg-surface-card text-txt-muted hover:text-txt-primary border border-border"
                }`}
              >
                {ex === "ALL" ? "All Markets" : ex}
              </button>
            ))}
          </div>

          <span className="text-xs font-mono text-txt-muted">
            Showing {filteredStocks.length} of {pages[0]?.total ?? 0} Supported Equities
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
          <p role="status" className="mb-4 text-xs text-txt-muted">{sync.status}{sync.updatedAt ? ` · Last quote ${new Date(sync.updatedAt).toLocaleString("en-IN", { timeZone: "Asia/Kolkata" })} IST` : " · Quotes load as companies enter view"}</p>
          {error && <p role="alert" className="mb-4 text-sm text-txt-muted">{error} <button onClick={() => void retry()}>Retry directory</button></p>}
          <div ref={grid} className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-3">
            {filteredStocks.map(s => <StockCard key={s.instrument_id} s={s} stale={!!s.timestamp && (sync.status !== "Live" || !sync.checkedAt || sync.checkedAt - Date.parse(s.timestamp) > 60000)} />)}
          </div>
          <div ref={sentinel} className="py-5 text-center text-xs text-txt-muted">
            {nextCursor && <button disabled={pending} onClick={() => void loadNext()}>{pending ? "Loading more companies..." : "Load more companies"}</button>}
          </div></div>
        )}
      </div>

    </div>
  );
}
