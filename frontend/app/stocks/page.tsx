"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { TrendingUp, TrendingDown, ArrowUpRight, Database, Globe2 } from "lucide-react";
import { StockSearch } from "@/components/market/StockSearch";
import { MarketIndicesBar } from "@/components/market/MarketIndicesBar";
import { DataState } from "@/components/ui/DataState";
import { fetchMarketArray } from "@/lib/market-client";

interface StockQuote {
  symbol: string;
  company_name: string;
  exchange: string;
  sector: string;
  price?: number;
  currency?: string;
  change?: number;
  change_percent?: number;
  data_status?: string;
  industry?: string;
  listing_exchanges?: string[];
}

export default function ExploreStocksPage() {
  const [stocks, setStocks] = useState<StockQuote[]>([]);
  const [filterExchange, setFilterExchange] = useState<string>("ALL");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [quotesUnavailable, setQuotesUnavailable] = useState(false);
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    const signal = AbortSignal.any([controller.signal, AbortSignal.timeout(12000)]);
    Promise.all([
      fetchMarketArray("/api/v1/stocks/universe", signal),
      fetchMarketArray("/api/v1/stocks", signal).catch(() => []),
    ])
      .then(([directory, quotes]) => {
        if (!directory.every(item => item && typeof item === "object" && typeof (item as StockQuote).symbol === "string" && typeof (item as StockQuote).company_name === "string")) throw new Error("Invalid directory response");
        if (controller.signal.aborted) return;
        const quotesBySymbol = new Map((quotes as StockQuote[]).map((quote) => [quote.symbol, quote]));
        setStocks((directory as StockQuote[]).map((stock) => ({ ...stock, ...quotesBySymbol.get(stock.symbol) })));
        setQuotesUnavailable(quotes.length === 0);
        setError("");
      })
      .catch(() => { if (!controller.signal.aborted) { setStocks([]); setError("The company directory could not be loaded."); } })
      .finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => controller.abort();
  }, [attempt]);
  const retry = () => { setLoading(true); setError(""); setAttempt(value => value + 1); };

  const filteredStocks = stocks.filter((s) =>
    filterExchange === "ALL" ? true : (s.listing_exchanges || [s.exchange]).includes(filterExchange)
  );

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
            Showing {filteredStocks.length} Supported Equities
          </span>
        </div>

        {/* Stock Grid */}
        {loading ? (
          <DataState loading title="Loading stock directory…" />
        ) : error ? (
          <DataState title="Stock directory unavailable" description={error} onRetry={retry} />
        ) : filteredStocks.length === 0 ? (
          <DataState title="No companies available" description="No directory entries match this exchange. Try another market or search by company." />
        ) : (
          <div>
          {quotesUnavailable && <p role="status" className="mb-4 text-sm text-txt-muted">Quotes are unavailable. You can still browse companies and open their research pages.</p>}
          <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-3">
            {filteredStocks.map((s) => {
              const isPositive = (s.change_percent ?? 0) >= 0;
              return (
                <Link
                  key={s.symbol}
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
                        <span className="text-xl font-extrabold text-txt-primary">
                          {s.currency === "INR" ? "₹" : "$"}{s.price.toFixed(2)}
                        </span>
                      ) : (
                        <span className="mt-1 text-[10px] font-semibold text-brand-bright">Open for latest available quote</span>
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
                      {s.data_status || "QUOTE ON DEMAND"}
                    </span>
                  </div>
                </Link>
              );
            })}
          </div></div>
        )}
      </div>

    </div>
  );
}
