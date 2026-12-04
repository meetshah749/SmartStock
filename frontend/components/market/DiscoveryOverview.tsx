"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { API_BASE_URL } from "@/lib/api-config";
import { DataState } from "@/components/ui/DataState";

interface Snapshot { symbol: string; change_percent: number | null; source: string; data_status: string }
interface Discovery { provider: string; scope: string; observed_instruments: number; expected_instruments: number; gainers: Snapshot[]; losers: Snapshot[]; breadth: Record<string, number> | null; unavailable: Record<string, string>; sectors?: {sector: string; average_change_percent: number; observed: number}[]; retrieved_at?: string; }

export function DiscoveryOverview() {
  const [data, setData] = useState<Discovery | null>(null);
  const [error, setError] = useState(false);
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    fetch(`${API_BASE_URL}/api/v1/market/overview`, { signal: AbortSignal.any([controller.signal, AbortSignal.timeout(25000)]) })
      .then(response => { if (!response.ok) throw new Error(); return response.json(); })
      .then(value => { if (!Array.isArray(value.gainers) || !Array.isArray(value.losers)) throw new Error(); setData(value); setError(false); })
      .catch(() => { if (!controller.signal.aborted) setError(true); });
    return () => controller.abort();
  }, [attempt]);
  if (error) return <DataState title="Market discovery unavailable" onRetry={() => setAttempt(value => value + 1)} />;
  if (!data) return <DataState loading title="Loading market discovery..." />;
  return <section className="workspace-panel space-y-4 p-5 sm:p-6">
    <h2 className="workspace-heading">Market discovery</h2>
    <p className="text-xs text-txt-muted">{data.provider} · {data.observed_instruments}/{data.expected_instruments} tracked instruments available</p>
    <p className="text-xs text-txt-muted">{data.scope}</p>
    {data.breadth && <p className="text-sm"><span className="mb-1 block text-xs text-txt-muted">Sample breadth: {data.breadth.observed} quotes with session change</span>Advancing {data.breadth.advancing} · Declining {data.breadth.declining} · Unchanged {data.breadth.unchanged}</p>}
    <div className="grid gap-5 sm:grid-cols-2">{(["gainers", "losers"] as const).map(kind => <div key={kind}><h3 className="text-sm font-medium capitalize">Top {kind} <span className="text-xs font-normal text-txt-muted">(up to 5)</span></h3>{data[kind].length ? <ul className="mt-2 divide-y divide-border">{data[kind].map(row => <li key={row.symbol} className="flex justify-between gap-3 py-3 text-sm"><Link href={`/stocks/${encodeURIComponent(row.symbol)}`} className="hover:underline">{row.symbol}<span className="block text-xs text-txt-muted">{row.data_status}</span></Link><span className={`font-numeric text-xs font-semibold ${kind === "gainers" ? "text-financial-profit" : "text-financial-loss"}`}>{row.change_percent != null && row.change_percent > 0 ? "+" : ""}{row.change_percent?.toFixed(2)}%</span></li>)}</ul> : <p className="mt-2 text-xs text-txt-muted">{data.breadth ? `No ${kind === "losers" ? "declining" : "advancing"} stocks in the observed sample.` : "Session changes unavailable for this sample."}</p>}</div>)}</div>
    {!!data.sectors?.length && <details className="border-t border-border pt-4"><summary className="cursor-pointer text-sm font-medium">Sector context · tracked-stock averages</summary><p className="mt-2 text-xs text-txt-muted">Averages of the disclosed sample, not licensed sector-index returns.</p><dl className="mt-3 grid gap-x-6 sm:grid-cols-2">{data.sectors.map(sector => <div key={sector.sector} className="flex justify-between gap-3 border-b border-border py-3 text-sm"><dt>{sector.sector}<span className="ml-2 text-xs text-txt-muted">{sector.observed} observed</span></dt><dd className={`font-numeric ${sector.average_change_percent >= 0 ? "text-financial-profit" : "text-financial-loss"}`}>{sector.average_change_percent > 0 ? "+" : ""}{sector.average_change_percent.toFixed(2)}%</dd></div>)}</dl></details>}
    {data.retrieved_at && <p className="text-xs text-txt-muted">Snapshot retrieved <time dateTime={data.retrieved_at}>{new Date(data.retrieved_at).toLocaleString("en-IN", {timeZone:"Asia/Kolkata"})} IST</time></p>}
    <details className="text-xs text-txt-muted"><summary className="cursor-pointer">Data coverage and unavailable feeds</summary><ul className="mt-3 space-y-2">{Object.entries(data.unavailable).map(([key, reason]) => <li key={key}>{reason}</li>)}</ul></details>
  </section>;
}
