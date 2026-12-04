"use client";
import Link from 'next/link';
import { FormEvent, useCallback, useEffect, useState } from 'react';
import { ProtectedRoute } from '@/components/auth/ProtectedRoute';
import { useAuth } from '@/lib/auth-context';
import { researchRequest } from '@/lib/research-api';

type Filters = { query: string; sector: string | null; exchange: string; min_price: number | null; max_price: number | null; min_change: number | null; max_change: number | null; min_volume: number | null; min_rsi: number | null; max_rsi: number | null; above_sma20: boolean; limit: number };
interface Row { currency?: string; technical_as_of?: string; symbol: string; price: number; change_percent: number | null; volume: number | null; rsi14: number | null; sma20: number | null; source: string; data_status: string; }
interface Result { results: Row[]; notice: string; coverage: { requested: number; observed: number; catalog_candidates: number; bounded: boolean } }
interface Saved { id: string; name: string; filters: Filters }
const initial: Filters = { query: '', sector: null, exchange: 'NSE', min_price: null, max_price: null, min_change: null, max_change: null, min_volume: null, min_rsi: null, max_rsi: null, above_sma20: false, limit: 20 };
const number = (value: number | null | undefined) => value == null || !Number.isFinite(value) ? 'Unavailable' : value.toLocaleString('en-IN', { maximumFractionDigits: 2 });

function Content() {
  const { accessToken } = useAuth();
  const [filters, setFilters] = useState(initial);
  const [saved, setSaved] = useState<Saved[]>([]);
  const [name, setName] = useState('');
  const [result, setResult] = useState<Result | null>(null);
  const [compare, setCompare] = useState('');
  const [comparison, setComparison] = useState<Row[]>([]);
  const [notice, setNotice] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const input = 'mt-1 block w-full rounded-md border border-border bg-surface-main p-2 text-sm';
  const reload = useCallback(async () => { if (accessToken) setSaved(await researchRequest<Saved[]>('/workspace/screens', accessToken)); }, [accessToken]);
  useEffect(() => { void Promise.resolve().then(reload).catch(cause => setError(cause instanceof Error ? cause.message : 'Saved screens unavailable')); }, [reload]);
  async function run(event?: FormEvent) {
    event?.preventDefault(); if (!accessToken) return;
    setBusy(true); setError('');
    try { setResult(await researchRequest<Result>('/workspace/screener', accessToken, 'POST', filters)); }
    catch (cause) { setError(cause instanceof Error ? cause.message : 'Screener unavailable'); setResult(null); }
    finally { setBusy(false); }
  }
  async function save() {
    if (!accessToken) return;
    setError(''); try { await researchRequest('/workspace/screens', accessToken, 'POST', { name, filters }); await reload(); }
    catch (cause) { setError(cause instanceof Error ? cause.message : 'Save failed'); }
  }
  async function compareStocks(event: FormEvent) {
    event.preventDefault(); if (!accessToken) return; setBusy(true); setError('');
    try { const data = await researchRequest<{ instruments: Row[]; notice: string; missing: string[] }>(`/workspace/compare?symbols=${encodeURIComponent(compare)}`, accessToken); setComparison(data.instruments); setNotice(`${data.notice} Missing: ${data.missing.join(', ') || 'none'}`); }
    catch (cause) { setComparison([]); setError(cause instanceof Error ? cause.message : 'Comparison unavailable'); }
    finally { setBusy(false); }
  }
  function table(rows: Row[]) { return <div className="overflow-x-auto"><table className="w-full text-left text-xs"><thead><tr>{['Instrument', 'Price', 'Session %', 'Volume', 'RSI14', 'SMA20', 'Source/status'].map(label => <th key={label} className="p-3">{label}</th>)}</tr></thead><tbody>{rows.map(row => <tr key={row.symbol} className="border-t border-border"><td className="p-3"><Link href={`/stocks/${encodeURIComponent(row.symbol)}`} className="text-brand-bright">{row.symbol}</Link></td>{[row.price, row.change_percent, row.volume, row.rsi14, row.sma20].map((value, index) => <td key={index} className="p-3 font-numeric">{number(value)}{index === 0 ? ` ${row.currency || "currency unknown"}` : ""}</td>)}<td className="p-3">{row.source} · {row.data_status}</td></tr>)}</tbody></table></div>; }
  return <div className="space-y-6"><div><h1 className="text-2xl font-semibold">Screener & comparison</h1><p className="mt-2 text-sm text-txt-muted">Combined filters over a disclosed, bounded directory sample. Provider failures and missing metrics never become matches.</p></div>
    {error && <p role="alert" className="rounded-md border border-border p-4 text-sm">{error}</p>}
    <form onSubmit={run} className="space-y-4 rounded-md border border-border bg-surface-card p-5"><div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4"><label className="text-xs">Company or symbol<input value={filters.query} onChange={event => setFilters({ ...filters, query: event.target.value })} className={input} /></label><label className="text-xs">Sector (exact directory name)<input value={filters.sector || ''} onChange={event => setFilters({ ...filters, sector: event.target.value || null })} className={input} /></label><label className="text-xs">Exchange<select value={filters.exchange} onChange={event => setFilters({ ...filters, exchange: event.target.value })} className={input}><option>NSE</option><option>BSE</option></select></label><label className="text-xs">Maximum instruments<input type="number" min={1} max={40} value={filters.limit} onChange={event => setFilters({ ...filters, limit: Number(event.target.value) })} className={input} /></label>
      {([['min_price', 'Minimum price'], ['max_price', 'Maximum price'], ['min_change', 'Minimum session change %'], ['max_change', 'Maximum session change %'], ['min_volume', 'Minimum volume'], ['min_rsi', 'Minimum RSI'], ['max_rsi', 'Maximum RSI']] as const).map(([key, label]) => <label key={key} className="text-xs">{label}<input type="number" step="any" value={filters[key] ?? ''} onChange={event => setFilters({ ...filters, [key]: event.target.value === '' ? null : Number(event.target.value) })} className={input} /></label>)}</div><label className="flex items-center gap-2 text-xs"><input type="checkbox" checked={filters.above_sma20} onChange={event => setFilters({ ...filters, above_sma20: event.target.checked })} />Price above 20-bar SMA</label><button disabled={busy} className="rounded-md bg-brand-primary px-4 py-2 text-sm text-white disabled:opacity-50">{busy ? 'Loading source metrics...' : 'Run screener'}</button></form>
    <section className="rounded-md border border-border p-5"><h2 className="font-medium">Saved screens</h2><div className="mt-3 flex flex-wrap items-end gap-3"><label className="min-w-0 flex-1 text-xs">Screen name<input value={name} maxLength={80} onChange={event => setName(event.target.value)} className={input} /></label><button onClick={save} disabled={!name.trim()} className="rounded-md border border-border px-4 py-2 text-sm">Save current filters</button></div><div className="mt-3 flex flex-wrap gap-3">{saved.map(item => <div key={item.id} className="flex items-center gap-2 rounded-md border border-border p-2 text-xs"><button onClick={() => setFilters(item.filters)}>{item.name} · Load filters</button><button aria-label={`Delete ${item.name}`} onClick={async () => { try { if (accessToken) { await researchRequest(`/workspace/screens/${item.id}`, accessToken, 'DELETE'); await reload(); } } catch (cause) { setError(cause instanceof Error ? cause.message : 'Delete failed'); } }}>Delete</button></div>)}</div></section>
    {result && <section className="rounded-md border border-border p-5"><h2 className="font-medium">Matches ({result.results.length})</h2><p className="mt-2 text-xs text-txt-muted">{result.notice} Observed {result.coverage.observed}/{result.coverage.requested}; catalog candidates {result.coverage.catalog_candidates}.</p>{result.results.length ? table(result.results) : <p className="mt-3 text-sm text-txt-muted">No available observations match these filters.</p>}</section>}
    <section className="rounded-md border border-border p-5"><h2 className="font-medium">Compare common metrics</h2><form onSubmit={compareStocks} className="mt-3 flex flex-wrap items-end gap-3"><label className="min-w-0 flex-1 text-xs">Two to six comma-separated symbols<input value={compare} onChange={event => setCompare(event.target.value)} placeholder="TCS,INFY" required className={input} /></label><button disabled={busy} className="rounded-md border border-border px-4 py-2 text-sm">Compare</button></form><p className="mt-3 text-xs text-txt-muted">{notice}</p>{!!comparison.length && table(comparison)}</section>
  </div>;
}
export default function Page() { return <ProtectedRoute><Content /></ProtectedRoute>; }
