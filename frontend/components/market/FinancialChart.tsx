"use client";

import { API_BASE_URL } from "@/lib/api-config";

import React, { useEffect, useState } from "react";
import {
  ResponsiveContainer,
  XAxis,
  YAxis,
  Tooltip,
  LineChart,
  Line,
  BarChart,
  Bar,
} from "recharts";
import { Clock } from "lucide-react";
import { DataState } from "@/components/ui/DataState";

interface PricePoint {
  timestamp: string;
  time_label: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
}

interface FinancialChartProps {
  symbol: string;
  currency?: string;
  dataStatus?: string;
}

interface ResearchIndicators {
  sma20?: (number | null)[];
  rsi14?: (number | null)[];
  macd?: { histogram?: (number | null)[] };
  latest?: { atr14?: number | null; bollinger_upper?: number | null; bollinger_lower?: number | null; session_vwap?: number | null };
  methodology?: { bollinger?: string; atr?: string; vwap?: string };
}

export function FinancialChart({ symbol, currency = "INR", dataStatus }: FinancialChartProps) {
  const [timeframe, setTimeframe] = useState("1M");
  const [data, setData] = useState<PricePoint[]>([]);
  const [indicators, setIndicators] = useState<ResearchIndicators | null>(null);
  const [indicatorTimes, setIndicatorTimes] = useState<string[]>([]);
  const [showRsi, setShowRsi] = useState(false);
  const [showMacd, setShowMacd] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    queueMicrotask(() => { if (!controller.signal.aborted) { setLoading(true); setIndicators(null); setIndicatorTimes([]); } });
    const signal = AbortSignal.any([controller.signal, AbortSignal.timeout(12000)]);
    // Fetch prices
    fetch(`${API_BASE_URL}/api/v1/stocks/${symbol}/prices?timeframe=${timeframe}`, { signal })
      .then((res) => { if (!res.ok) throw new Error("Price history unavailable"); return res.json(); })
      .then((prices) => {
        if (!Array.isArray(prices) || !prices.every(point => point && typeof point.timestamp === "string" && typeof point.close === "number" && Number.isFinite(point.close))) throw new Error("Invalid price history");
        if (!controller.signal.aborted) { setData(prices); setError(""); }
      })
      .catch(() => { if (!controller.signal.aborted) { setData([]); setError("The provider could not return valid price history."); } })
      .finally(() => { if (!controller.signal.aborted) setLoading(false); });

    // Fetch indicators
    fetch(`${API_BASE_URL}/api/v1/stocks/${symbol}/indicators?timeframe=${timeframe}`, { signal })
      .then((res) => (res.ok ? res.json() : null))
      .then((indData) => {
        if (!controller.signal.aborted) {
          setIndicators(indData?.indicators ?? null);
          setIndicatorTimes(Array.isArray(indData?.timestamps) ? indData.timestamps : []);
        }
      })
      .catch(() => {});
    return () => controller.abort();
  }, [symbol, timeframe, attempt]);

  const chartColor = "var(--brand-primary)";

  // Merge price data with indicators for rendering
  const timeIndex = new Map(indicatorTimes.map((stamp, index) => [stamp, index]));
  const mergedData = data.map(pt => {
    const index = timeIndex.get(pt.timestamp);
    return {
      ...pt,
      sma20: index === undefined ? null : indicators?.sma20?.[index] ?? null,
      rsi: index === undefined ? null : indicators?.rsi14?.[index] ?? null,
      macdHist: index === undefined ? null : indicators?.macd?.histogram?.[index] ?? null,
    };
  });
  const latestAligned = indicatorTimes.at(-1) === data.at(-1)?.timestamp && data.length > 0;
  const metric = (value: number | null | undefined) => latestAligned && typeof value === "number" && Number.isFinite(value)
    ? new Intl.NumberFormat("en-IN", { style: "currency", currency, maximumFractionDigits: 2 }).format(value)
    : "Unavailable";

  return (
    <div className="w-full rounded-xl bg-surface-card border border-border p-6 flex flex-col gap-6 ">
      
      {/* Top Chart Controls Bar */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 border-b border-border/50 pb-4">
        
        {/* Timeframe Buttons */}
        <div className="flex flex-wrap items-center gap-1.5 p-1 rounded-xl bg-surface-main border border-border">
          {["1D", "1W", "1M", "3M", "6M", "1Y", "5Y"].map((tf) => (
            <button
              key={tf}
              aria-pressed={timeframe === tf}
              onClick={() => setTimeframe(tf)}
              className={`px-3 py-1 rounded-lg text-xs font-medium transition-colors ${
                timeframe === tf
                  ? "bg-brand-primary text-white shadow"
                  : "text-txt-muted hover:text-txt-primary"
              }`}
            >
              {tf}
            </button>
          ))}
        </div>

        {/* Technical Indicators Toggles & Status Pill */}
        <div className="flex flex-wrap items-center gap-3">
          <button
            aria-pressed={showRsi}
            onClick={() => setShowRsi(!showRsi)}
            className={`px-3 py-1 rounded-lg text-xs font-medium border transition-colors ${
              showRsi
                ? "bg-ai-violet/20 text-ai-light border-ai-violet/40"
                : "bg-surface-elevated text-txt-muted border-border hover:text-txt-primary"
            }`}
          >
            RSI (14)
          </button>

          <button
            aria-pressed={showMacd}
            onClick={() => setShowMacd(!showMacd)}
            className={`px-3 py-1 rounded-lg text-xs font-medium border transition-colors ${
              showMacd
                ? "bg-brand-primary/20 text-brand-bright border-brand-primary/40"
                : "bg-surface-elevated text-txt-muted border-border hover:text-txt-primary"
            }`}
          >
            MACD
          </button>

          <div className="flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-financial-warning/10 text-financial-warning border border-financial-warning/20 text-xs font-medium uppercase">
            <Clock className="w-3 h-3" />
            <span>{dataStatus || "Data status unavailable"}</span>
          </div>
        </div>

      </div>

      <p className="text-xs text-txt-muted">Historical closing prices for {symbol}. {data.length} observed bars{data.length ? ` from ${data[0].time_label} to ${data[data.length - 1].time_label}` : ''}. {data.length ? `First close ${metric(data[0].close)}; latest close ${metric(data[data.length - 1].close)}.` : ''}</p>
      {/* Historical price chart */}
      <div className="min-w-0 w-full h-72 sm:h-80 relative overflow-hidden">
        {loading ? (
          <div className="w-full h-full flex items-center justify-center text-xs text-txt-muted animate-pulse">
            Loading chart data...
          </div>
        ) : error || data.length === 0 ? (
          <DataState title="Price history unavailable" description={error || "No historical prices were returned for this period."} onRetry={() => setAttempt(value => value + 1)} />
        ) : (
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={mergedData} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
              <XAxis
                dataKey="time_label"
                stroke="var(--text-muted)"
                fontSize={12}
                tickLine={false}
                axisLine={false}
              />
              <YAxis
                domain={["auto", "auto"]}
                stroke="var(--text-muted)"
                fontSize={12}
                tickLine={false}
                axisLine={false}
                tickFormatter={(val) => `${currency === "INR" ? "₹" : "$"}${val}`}
              />
              <Tooltip
                contentStyle={{
                  backgroundColor: "var(--bg-card)",
                  borderColor: "var(--border)",
                  borderRadius: "0.75rem",
                  color: "var(--text-primary)",
                  fontSize: "12px",
                }}
                formatter={(val: any) => [`${currency === "INR" ? "₹" : "$"}${val}`, "Close Price"]}
              />
              <Line
                type="linear"
                dataKey="close"
                stroke={chartColor}
                strokeWidth={2}
                dot={false}
                isAnimationActive={false}
              />
            </LineChart>
          </ResponsiveContainer>
        )}
      </div>

      <dl aria-label="Research indicators" className="grid gap-4 border-t border-border pt-4 sm:grid-cols-3">
        <div><dt className="text-xs text-txt-muted">ATR (14 bars)</dt><dd className="mt-1 text-sm font-numeric">{metric(indicators?.latest?.atr14)}</dd></div>
        <div><dt className="text-xs text-txt-muted">Bollinger bands (20 bars)</dt><dd className="mt-1 text-sm font-numeric">{metric(indicators?.latest?.bollinger_lower)} / {metric(indicators?.latest?.bollinger_upper)}</dd></div>
        <div><dt className="text-xs text-txt-muted">Session VWAP</dt><dd className="mt-1 text-sm font-numeric">{metric(indicators?.latest?.session_vwap)}</dd></div>
      </dl>
      <details className="text-xs text-txt-muted"><summary className="cursor-pointer">Indicator methodology</summary><p className="mt-2">{indicators?.methodology?.bollinger || "Bollinger calculation unavailable."} · {indicators?.methodology?.atr || "ATR calculation unavailable."}</p><p className="mt-2">{indicators?.methodology?.vwap || "Session VWAP requires verified intraday bars and volume."} Warmup values remain unavailable. These measures describe historical bars, not predicted returns.</p></details>

      {/* Optional RSI Indicator Sub-chart */}
      {showRsi && (
        <div className="w-full h-36 pt-4 border-t border-border/50">
          <div className="flex items-center justify-between mb-2">
            <span className="text-xs font-medium text-ai-light uppercase tracking-wider">RSI (14) Sub-chart</span>
            <span className="text-xs font-mono text-txt-muted">Overbought ≥ 70 | Oversold ≤ 30</span>
          </div>
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={mergedData} margin={{ top: 5, right: 10, left: -20, bottom: 0 }}>
              <XAxis dataKey="time_label" hide />
              <YAxis domain={[0, 100]} stroke="var(--text-muted)" fontSize={12} axisLine={false} tickLine={false} />
              <Tooltip
                contentStyle={{ backgroundColor: "var(--bg-card)", borderColor: "var(--border)", color: "var(--text-primary)", fontSize: "12px" }}
              />
              <Line type="linear" dataKey="rsi" stroke="var(--text-secondary)" strokeWidth={1.5} dot={false} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      )}

      {/* Optional MACD Indicator Sub-chart */}
      {showMacd && (
        <div className="w-full h-36 pt-4 border-t border-border/50">
          <div className="flex items-center justify-between mb-2">
            <span className="text-xs font-medium text-brand-bright uppercase tracking-wider">MACD Histogram Sub-chart</span>
            <span className="text-xs font-mono text-txt-muted">Signal Line Cross overs</span>
          </div>
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={mergedData} margin={{ top: 5, right: 10, left: -20, bottom: 0 }}>
              <XAxis dataKey="time_label" hide />
              <YAxis stroke="var(--text-muted)" fontSize={12} axisLine={false} tickLine={false} />
              <Tooltip
                contentStyle={{ backgroundColor: "var(--bg-card)", borderColor: "var(--border)", color: "var(--text-primary)", fontSize: "12px" }}
              />
              <Bar dataKey="macdHist" fill="var(--brand-primary)" />
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}

    </div>
  );
}
