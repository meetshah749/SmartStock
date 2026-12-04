"use client";
import { useState } from 'react';
import { useAuth } from '@/lib/auth-context';
import { researchRequest } from '@/lib/research-api';

interface Metrics {
  daily_observations: number; start: string; end: string; methodology: string;
  annualized_volatility_percent: number; max_drawdown_percent: number; sharpe: number | null; sortino: number | null;
  historical_var_95_percent: number; historical_cvar_95_percent: number; beta: number | null;
  benchmark_correlation: number | null; benchmark_observations: number; correlation: Record<string, Record<string, number | null>>;
}
interface Risk { status: string; notice: string; cash_rupees?: number; metrics: Metrics | null; allocations: { symbol: string; instrument_id: string; weight: number; value_rupees: number; data_status: string }[]; }
export function PortfolioRisk() {
  const { accessToken } = useAuth();
  const [data, setData] = useState<Risk | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  async function load() {
    if (!accessToken) return; setBusy(true); setError(''); setData(null);
    try { setData(await researchRequest<Risk>('/portfolio/risk', accessToken)); }
    catch (cause) { setError(cause instanceof Error ? cause.message : 'Risk unavailable'); }
    finally { setBusy(false); }
  }
  const format = (value: number | null | undefined) => value == null || !Number.isFinite(value) ? 'Unavailable' : value.toFixed(3);
  const metrics = data?.metrics;
  return <section className="space-y-4 rounded-md border border-border bg-surface-card p-5"><div className="flex flex-wrap items-center justify-between gap-3"><h2 className="text-lg font-semibold">Portfolio risk scenario</h2><button disabled={busy} onClick={load} className="rounded-md border border-border px-4 py-2 text-sm">{busy ? 'Aligning adjusted history...' : 'Calculate current-weight scenario'}</button></div><p className="text-xs text-txt-muted">Uses current holdings and cash weights over adjusted historical returns. This is a daily-rebalanced scenario, not your cash-flow-adjusted account performance. Up to 20 holdings; at least 30 shared daily returns. Unknown adjustment remains unavailable.</p>{error && <p role="alert" className="text-sm">{error}</p>}{data && <><p role="status" className="text-sm text-txt-muted">{data.status} · {data.notice}</p>{data.allocations?.length > 0 && <div className="overflow-x-auto"><table className="w-full text-left text-xs"><thead><tr><th className="p-2">Instrument</th><th className="p-2">Current weight</th><th className="p-2">Value (INR)</th><th className="p-2">Quote status</th></tr></thead><tbody>{data.allocations.map(row => <tr key={row.instrument_id} className="border-t border-border"><td className="p-2">{row.symbol}</td><td className="p-2">{(row.weight*100).toFixed(2)}%</td><td className="p-2">{row.value_rupees.toFixed(2)}</td><td className="p-2">{row.data_status}</td></tr>)}</tbody></table></div>}{metrics && <><p className="text-xs text-txt-muted">{metrics.start}–{metrics.end} · {metrics.daily_observations} daily returns · {metrics.benchmark_observations} benchmark-aligned returns</p><dl className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">{([['Annualized volatility %', metrics.annualized_volatility_percent], ['Max drawdown %', metrics.max_drawdown_percent], ['Sharpe (0% risk-free)', metrics.sharpe], ['Sortino (0% target)', metrics.sortino], ['One-day VaR 95% %', metrics.historical_var_95_percent], ['One-day CVaR 95% %', metrics.historical_cvar_95_percent], ['Beta to Nifty 50', metrics.beta], ['Benchmark correlation', metrics.benchmark_correlation]] as const).map(([label, value]) => <div key={label}><dt className="text-xs text-txt-muted">{label}</dt><dd className="mt-1 font-numeric">{format(value)}</dd></div>)}</dl><details className="text-xs text-txt-muted"><summary className="cursor-pointer">Methodology and correlations</summary><p className="mt-2">{metrics.methodology}</p><div className="mt-3 overflow-x-auto"><table className="w-full text-left"><thead><tr><th className="p-2">Daily returns</th>{Object.keys(metrics.correlation).map(symbol => <th className="p-2" key={symbol}>{symbol}</th>)}</tr></thead><tbody>{Object.entries(metrics.correlation).map(([symbol, values]) => <tr key={symbol}><th className="p-2">{symbol}</th>{Object.entries(values).map(([peer, value]) => <td className="p-2" key={peer}>{format(value)}</td>)}</tr>)}</tbody></table></div></details></>}</>}</section>;
}
