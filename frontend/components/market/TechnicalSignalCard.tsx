"use client";

import { API_BASE_URL } from "@/lib/api-config";

import React, { useCallback, useEffect, useRef, useState } from "react";
import { TrendingUp, TrendingDown, Minus, RefreshCw } from "lucide-react";

interface FeatureAttribution {
  name: string;
  impact: string;
  direction: "BULLISH" | "BEARISH" | "NEUTRAL";
  description: string;
}

interface AIPredictionPayload {
  symbol: string;
  current_price: number;
  signal: "BULLISH" | "BEARISH" | "NEUTRAL";
  confidence_percent: number;
  score: number;
  technical_indicators: {
    rsi_14: number;
    sma_20: number;
    sma_50: number;
    momentum_5d_percent: number;
    volatility_percent: number;
  };
  price_targets: {
    target_1d: number;
    target_5d: number;
    target_30d: number;
  };
  feature_attributions: FeatureAttribution[];
  disclaimer: string;
  generated_at: string;
}

export function TechnicalSignalCard({ symbol, currency = "INR" }: { symbol: string; currency?: string }) {
  const [prediction, setPrediction] = useState<AIPredictionPayload | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedHorizon, setSelectedHorizon] = useState<"1d" | "5d" | "30d">("5d");

  const pending = useRef<AbortController | null>(null);
  const fetchPrediction = useCallback(async () => {
    pending.current?.abort();
    const controller = new AbortController(); pending.current = controller;
    setLoading(true); setError(null);
    try {
      const res = await fetch(`${API_BASE_URL}/api/v1/stocks/${encodeURIComponent(symbol)}/prediction`, { signal: AbortSignal.any([controller.signal, AbortSignal.timeout(20000)]) });
      if (!res.ok) throw new Error("Could not load the technical signal.");
      const data = await res.json();
      if (!controller.signal.aborted) setPrediction(data);
    } catch (cause) { if (!controller.signal.aborted) setError(cause instanceof Error ? cause.message : "Signal unavailable"); }
    finally { if (!controller.signal.aborted) setLoading(false); }
  }, [symbol]);
  useEffect(() => { void Promise.resolve().then(fetchPrediction); return () => pending.current?.abort(); }, [fetchPrediction]);

  if (loading) {
    return (
      <div className="p-6 rounded-xl bg-surface-card border border-border flex items-center justify-center gap-3">
        <RefreshCw className="w-5 h-5 text-ai-light animate-spin" />
        <span className="text-xs font-semibold text-txt-muted">Calculating technical signals...</span>
      </div>
    );
  }

  if (error || !prediction) {
    return (
      <div className="p-4 rounded-xl bg-surface-card border border-border text-xs text-txt-muted text-center">
        <span>Technical signal unavailable for {symbol}.</span><button onClick={fetchPrediction} className="secondary-button ml-3">Try again</button>
      </div>
    );
  }

  const isBullish = prediction.signal === "BULLISH";
  const isBearish = prediction.signal === "BEARISH";

  const targetPrice =
    selectedHorizon === "1d"
      ? prediction.price_targets.target_1d
      : selectedHorizon === "5d"
      ? prediction.price_targets.target_5d
      : prediction.price_targets.target_30d;

  const pctDiff = (((targetPrice - prediction.current_price) / prediction.current_price) * 100).toFixed(2);

  const money = (value: number) => value.toLocaleString("en-IN", { style: "currency", currency, maximumFractionDigits: 2 });
  return <section className="workspace-panel space-y-5 p-5 sm:p-6" aria-label="Technical rule analysis">
    <header className="flex items-start justify-between gap-4">
      <div><h2 className="section-heading">Rule-based analysis</h2><p className="mt-1 text-sm text-txt-secondary">A technical interpretation of historical prices. This is separate from the evaluated model in AI insights.</p></div>
      <button onClick={fetchPrediction} className="icon-button" title="Recalculate Technical Signal" aria-label="Recalculate Technical Signal"><RefreshCw className="h-4 w-4" /></button>
    </header>
    <div className="flex flex-wrap items-center gap-x-10 gap-y-4 border-y border-border py-5">
      <div><p className="text-xs text-txt-muted">Technical direction</p><p className={`mt-1 flex items-center gap-2 text-xl font-semibold ${isBullish ? "text-financial-profit" : isBearish ? "text-financial-loss" : "text-txt-secondary"}`}>{isBullish ? <TrendingUp className="h-5 w-5" /> : isBearish ? <TrendingDown className="h-5 w-5" /> : <Minus className="h-5 w-5" />}{prediction.signal}</p></div>
      <div><p className="text-xs text-txt-muted">Rule score</p><p className="mt-1 font-numeric text-xl">{prediction.score > 0 ? "+" : ""}{prediction.score}<span className="ml-2 text-xs text-txt-muted">points</span></p></div>
      <p className="max-w-lg text-xs text-txt-muted">Uses 3M of daily history. Its RSI uses a simple 14-session average, so it can differ from the Wilder RSI above. Rule scores are not probabilities of future returns.</p>
    </div>
    <div><h3 className="text-sm font-semibold">What drives this signal</h3>
      <div className="mt-2 divide-y divide-border">{prediction.feature_attributions.map((factor, index) => <article key={index} className="py-4">
        <div className="flex flex-wrap items-center justify-between gap-2"><h4 className="text-sm font-medium">{factor.name}</h4><span className={`font-numeric text-sm ${factor.direction === "BULLISH" ? "text-financial-profit" : factor.direction === "BEARISH" ? "text-financial-loss" : "text-txt-muted"}`}>{factor.impact.replace("%", "")} pts</span></div>
        <p className="mt-1 text-sm text-txt-secondary">{index === 0 ? `Rule RSI (simple average): ${prediction.technical_indicators.rsi_14.toFixed(1)}. ${factor.direction === "BULLISH" ? "Below the rule threshold of 35; this does not establish that a rebound will occur." : factor.direction === "BEARISH" ? "Above the rule threshold of 68; this does not establish that a decline will occur." : "Within the rule engine's neutral range."}` : factor.name.includes("Momentum") ? `Five-session price change: ${prediction.technical_indicators.momentum_5d_percent.toFixed(2)}%. Price movement alone does not identify who is buying or selling.` : factor.description}</p>
      </article>)}</div>
    </div>
    <details className="border-t border-border pt-4">
      <summary className="cursor-pointer text-sm font-medium">Illustrative price scenarios</summary>
      <div className="mt-4 space-y-4">
        <p className="text-sm text-txt-secondary">Fixed offsets from the latest historical close, not forecasts or price targets validated against future returns.</p>
        <div className="flex flex-wrap items-center justify-between gap-4"><div role="group" aria-label="Illustrative scenario horizon" className="flex flex-wrap gap-2">{(["1d", "5d", "30d"] as const).map(h => <button key={h} aria-pressed={selectedHorizon === h} onClick={() => setSelectedHorizon(h)} className={selectedHorizon === h ? "workspace-button" : "secondary-button"}>{h.toUpperCase()}</button>)}</div><p className="flex flex-wrap items-baseline gap-3"><span className="font-numeric text-2xl font-semibold">{money(targetPrice)}</span><span className="text-sm text-txt-secondary">{Number(pctDiff) >= 0 ? "+" : ""}{pctDiff}% illustrative offset</span></p></div>
        <p className="text-xs text-txt-muted">Historical reference close: {money(prediction.current_price)}.</p>
      </div>
    </details>
    <p className="border-t border-border pt-4 text-xs text-txt-muted">Calculated {new Date(prediction.generated_at).toLocaleString("en-IN", {timeZone:"Asia/Kolkata"})} IST. {prediction.disclaimer}</p>
  </section>;
}
