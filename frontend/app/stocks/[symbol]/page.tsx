"use client";

import { API_BASE_URL } from "@/lib/api-config";

import React, { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import {
  TrendingUp,
  TrendingDown,
  Clock,
  Activity,
  ArrowLeft,
  AlertTriangle,
} from "lucide-react";
import { FinancialChart } from "@/components/market/FinancialChart";
import { TradeModal } from "@/components/trading/TradeModal";
import { TechnicalSignalCard } from "@/components/market/TechnicalSignalCard";
import { MarketNewsFeed } from "@/components/market/MarketNewsFeed";
import { WatchlistPicker } from "@/components/market/WatchlistPicker";
import { ResearchWorkspace } from "@/components/market/ResearchWorkspace";
import { WorkspaceTabs } from "@/components/ui/Workspace";
import { SmartStockAssessment } from "@/components/market/SmartStockAssessment";
import { useAuth } from "@/lib/auth-context";

interface StockDetails {
  symbol: string;
  company_name: string;
  exchange: string;
  sector: string;
  currency: string;
  description: string;
  industry?: string;
  isin?: string;
  source?: string;
  classification_source?: string;
  quote: {
    price: number;
    change: number | null;
    change_percent: number | null;
    open: number;
    high: number;
    low: number;
    prev_close: number;
    volume: number;
    data_status: string;
    timestamp: string;
  };
}

export default function StockDetailPage() {
  const params = useParams();
  const router = useRouter();
  const { user } = useAuth();
  const symbol = (params?.symbol as string)?.toUpperCase() || "RELIANCE";

  const [details, setDetails] = useState<StockDetails | null>(null);
  const [indicators, setIndicators] = useState<{ latest?: { rsi?: number | null; rsi_status?: string; macd_status?: string; sma20?: number | null } } | null>(null);
  const [loading, setLoading] = useState(true);
  const [tradeModal, setTradeModal] = useState<"buy" | "sell" | null>(null);
  const [attempt, setAttempt] = useState(0);

  const fetchStockData = () => setAttempt(value => value + 1);

  useEffect(() => {
    const controller = new AbortController();
    const signal = AbortSignal.any([controller.signal, AbortSignal.timeout(25000)]);
    queueMicrotask(() => { if (!controller.signal.aborted) { setLoading(true); setDetails(null); setIndicators(null); } });
    fetch(`${API_BASE_URL}/api/v1/stocks/${encodeURIComponent(symbol)}`, { signal })
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => { if (!controller.signal.aborted) setDetails(data && typeof data === "object" && data.quote && Number.isFinite(data.quote.price) && typeof data.symbol === "string" ? data : null); })
      .catch(() => {})
      .finally(() => { if (!controller.signal.aborted) setLoading(false); });

    fetch(`${API_BASE_URL}/api/v1/stocks/${encodeURIComponent(symbol)}/indicators?timeframe=1M`, { signal })
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => {
        if (data && !controller.signal.aborted) setIndicators(data.indicators);
      })
      .catch(() => {});
    return () => controller.abort();
  }, [symbol, attempt]);

  if (loading) {
    return (
      <div className="py-16 text-center text-xs text-txt-muted animate-pulse">
        Loading stock market data for {symbol}...
      </div>
    );
  }

  if (!details) {
    return (
      <div className="max-w-md mx-auto my-12 p-8 text-center rounded-xl bg-surface-card border border-border space-y-4">
        <AlertTriangle className="w-10 h-10 text-financial-warning mx-auto" />
        <h1 className="text-xl font-bold text-txt-primary">Stock data unavailable</h1>
        <p className="text-xs text-txt-muted">We could not load a valid quote for &quot;{symbol}&quot;. Check the symbol or try again when the provider is available.</p>
        <button onClick={fetchStockData} className="rounded-md border border-border px-4 py-2 text-sm">Try again</button>
        <button
          onClick={() => router.push("/stocks")}
          className="px-6 py-2.5 rounded-xl bg-brand-primary text-white font-bold text-xs"
        >
          Explore Other Stocks
        </button>
      </div>
    );
  }

  const quote = details.quote;
  const hasChange = typeof quote.change === "number" && Number.isFinite(quote.change) && typeof quote.change_percent === "number" && Number.isFinite(quote.change_percent);
  const isPositive = hasChange && quote.change_percent! >= 0;

  return (
    <div className="space-y-8">
      
      {/* Top Navigation */}
      <button
        onClick={() => router.back()}
        className="inline-flex items-center gap-2 text-xs font-semibold text-txt-secondary hover:text-txt-primary transition-colors"
      >
        <ArrowLeft className="w-4 h-4" /> Back to Stock Discovery
      </button>

      {/* Stock Quote Header */}
      <div className="p-5 sm:p-6 rounded-xl bg-surface-card border border-border flex flex-col md:flex-row items-start md:items-center justify-between gap-6">
        <div className="space-y-2">
          <div className="flex flex-wrap items-center gap-3">
            <h1 className="page-heading">{details.symbol}</h1>
            <span className="text-xs font-bold uppercase px-2.5 py-1 rounded bg-surface-elevated border border-border text-txt-muted">
              {details.exchange}
            </span>
            <span className="text-xs font-bold uppercase px-2.5 py-1 rounded bg-financial-warning/10 text-financial-warning border border-financial-warning/30 flex items-center gap-1">
              <Clock className="w-3.5 h-3.5" /> {quote.data_status || "Data status unavailable"}
            </span>
          </div>
          <p className="text-sm font-semibold text-txt-secondary">{details.company_name}</p>
          <span className="inline-block text-xs font-mono text-txt-muted">Sector: {details.sector}</span>
        </div>

        {/* Pricing & Quick Actions */}
        <div className="flex flex-col md:items-end gap-3 font-numeric w-full md:w-auto border-t md:border-t-0 pt-4 md:pt-0 border-border/50">
          <div className="flex items-baseline gap-3">
            <span className="text-3xl font-semibold text-txt-primary">
              {details.currency === "INR" ? "₹" : "$"}
              {quote.price.toFixed(2)}
            </span>
            <div
              className={`flex items-center gap-1 text-sm font-bold px-2.5 py-1 rounded-lg ${
                !hasChange ? "bg-surface-elevated text-txt-muted" : isPositive ? "bg-financial-profit/15 text-financial-profit" : "bg-financial-loss/15 text-financial-loss"
              }`}
            >
              {hasChange && (isPositive ? <TrendingUp className="w-4 h-4" /> : <TrendingDown className="w-4 h-4" />)}
              <span>
                {hasChange ? `${isPositive ? "+" : ""}${quote.change!.toFixed(2)} (${quote.change_percent}%)` : "Session change unavailable"}
              </span>
            </div>
          </div>

          <div className="flex items-center gap-3 w-full sm:w-auto">
            <button
              onClick={() => {
                if (!user) {
                  router.push("/login");
                } else {
                  setTradeModal("buy");
                }
              }}
              className="flex-1 sm:flex-none px-6 py-2.5 rounded-xl bg-financial-profit hover:bg-financial-profitLight text-white font-semibold text-xs"
            >
              Virtual Buy
            </button>
            <button
              onClick={() => {
                if (!user) {
                  router.push("/login");
                } else {
                  setTradeModal("sell");
                }
              }}
              className="flex-1 sm:flex-none px-6 py-2.5 rounded-xl bg-financial-loss hover:bg-financial-lossLight text-white font-semibold text-xs"
            >
              Virtual Sell
            </button>
          </div>
        </div>
      </div>

      {/* Main Grid: Chart & Indicators */}
      <SmartStockAssessment symbol={details.symbol} />
      {(["NSE", "BSE"].includes(details.exchange)) && <WatchlistPicker symbol={details.symbol} exchange={details.exchange} />}
      <ResearchWorkspace symbol={details.symbol} exchange={details.exchange} renderSections={panels => (
        <WorkspaceTabs label="Company research" items={[
          {id: "overview", label: "Overview", content: <div className="space-y-6">
            <FinancialChart symbol={details.symbol} currency={details.currency} dataStatus={quote.data_status} />
          <div className="p-6 rounded-xl bg-surface-card border border-border space-y-3">
            <h3 className="text-base font-bold text-txt-primary">Company Profile</h3>
            {details.description && <p className="text-sm text-txt-secondary leading-relaxed">{details.description}</p>}
            <dl className="grid gap-5 text-sm sm:grid-cols-2 lg:grid-cols-4">
              <div><dt className="text-xs text-txt-muted">Company</dt><dd className="mt-1 font-medium">{details.company_name}</dd></div>
              <div><dt className="text-xs text-txt-muted">Exchange</dt><dd className="mt-1">{details.exchange}</dd></div>
              {details.industry && <div><dt className="text-xs text-txt-muted">Industry</dt><dd className="mt-1">{details.industry}</dd></div>}
              {details.isin && <div><dt className="text-xs text-txt-muted">ISIN</dt><dd className="mt-1 break-all font-mono text-xs">{details.isin}</dd></div>}
            </dl>
            <p className="border-t border-border pt-3 text-xs text-txt-muted">Company identifiers: {details.source || "Selected market provider"}.{details.classification_source ? ` Sector and industry: ${details.classification_source}.` : ""}{!details.description ? " A business description is not included in this source." : ""}</p>
          </div>

          </div>},
          {id: "technicals", label: "Technicals", content: <div className="space-y-6">
          {/* One-month indicator snapshot */}
          <div className="p-6 rounded-xl bg-surface-card border border-border space-y-4">
            <h3 className="text-base font-bold text-txt-primary flex items-center gap-2">
              <Activity className="w-5 h-5 text-ai-violet" /> Technical indicators
            </h3>
            <p className="text-xs text-txt-muted">Daily bars over 1M. Wilder RSI (14), MACD (12, 26, 9) and simple moving average. Insufficient warmup stays unavailable.</p>

            <div className="grid gap-4 font-numeric text-sm md:grid-cols-3">
              <div className="space-y-2 border-b border-border pb-3 md:border-b-0 md:border-r md:pr-4 last:border-0">
                <span className="text-txt-secondary font-semibold">RSI (14) · Wilder</span>
                <span className="block font-semibold text-txt-primary">
                  {typeof indicators?.latest?.rsi === "number" && Number.isFinite(indicators.latest.rsi) ? `${indicators.latest.rsi} (${indicators.latest.rsi_status || "Status unavailable"})` : "Unavailable"}
                </span>
              </div>

              <div className="space-y-2 border-b border-border pb-3 md:border-b-0 md:border-r md:pr-4 last:border-0">
                <span className="text-txt-secondary font-semibold">MACD momentum</span>
                <span className={`block font-semibold ${indicators?.latest?.macd_status === "BULLISH" ? "text-financial-profit" : indicators?.latest?.macd_status === "BEARISH" ? "text-financial-loss" : "text-txt-muted"}`}>
                  {indicators?.latest?.macd_status || "Unavailable"}
                </span>
              </div>

              <div className="space-y-2 border-b border-border pb-3 md:border-b-0 md:border-r md:pr-4 last:border-0">
                <span className="text-txt-secondary font-semibold">20-session SMA</span>
                <span className="block font-semibold text-txt-primary">
                  {typeof indicators?.latest?.sma20 === "number" && Number.isFinite(indicators.latest.sma20) ? `${details.currency === "INR" ? "₹" : "$"}${indicators.latest.sma20}` : "Unavailable"}
                </span>
              </div>
            </div>
          </div>


            <TechnicalSignalCard symbol={details.symbol} currency={details.currency} />
          </div>},
          {id: "fundamentals", label: "Fundamentals", content: panels.fundamentals},
          {id: "statements", label: "Statements", content: panels.statements},
          {id: "news", label: "News", content: <div className="space-y-6">{panels.news}<MarketNewsFeed tickerSymbol={details.symbol} /></div>},
          {id: "ai", label: "AI insights", content: panels.ai},
        ]} />
      )} />

      {/* Trade Modal */}
      {tradeModal && (
        <TradeModal
          symbol={details.symbol}
          companyName={details.company_name}
          price={quote.price}
          currency={details.currency}
          orderType={tradeModal}
          onClose={() => setTradeModal(null)}
          onSuccess={fetchStockData}
        />
      )}

    </div>
  );
}
