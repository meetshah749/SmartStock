"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { API_BASE_URL } from "@/lib/api-config";
import { DataState } from "@/components/ui/DataState";

interface Snapshot { symbol: string; change_percent: number | null; source: string; data_status: string }
interface Discovery { provider: string; scope: string; observed_instruments: number; expected_instruments: number; gainers: Snapshot[]; losers: Snapshot[]; breadth: Record<string, number> | null; unavailable: Record<string, string> }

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
  return <section className="space-y-4 rounded-md border border-border bg-surface-card p-5">
    <h2 className="text-lg font-semibold">Market discovery</h2>
    <p className="text-xs text-txt-muted">{data.provider} · {data.observed_instruments}/{data.expected_instruments} tracked instruments available</p>
    <p className="text-xs text-txt-muted">{data.scope}</p>
    {data.breadth && <p className="text-sm">Advancing {data.breadth.advancing} · Declining {data.breadth.declining} · Unchanged {data.breadth.unchanged}</p>}
    <div className="grid gap-5 sm:grid-cols-2">{(["gainers", "losers"] as const).map(kind => <div key={kind}><h3 className="text-sm font-medium capitalize">Tracked {kind}</h3>{data[kind].length ? <ul className="mt-2 divide-y divide-border">{data[kind].map(row => <li key={row.symbol} className="flex justify-between gap-3 py-2 text-sm"><Link href={`/stocks/${encodeURIComponent(row.symbol)}`} className="hover:underline">{row.symbol}<span className="block text-[10px] text-txt-muted">{row.data_status}</span></Link><span className="font-numeric">{row.change_percent?.toFixed(2)}%</span></li>)}</ul> : <p className="mt-2 text-xs text-txt-muted">No observations available.</p>}</div>)}</div>
    <details className="text-xs text-txt-muted"><summary className="cursor-pointer">Data coverage and unavailable feeds</summary><ul className="mt-3 space-y-2">{Object.entries(data.unavailable).map(([key, reason]) => <li key={key}>{reason}</li>)}</ul></details>
  </section>;
}
