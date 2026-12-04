"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ArrowDownLeft, ArrowUpRight, ChevronRight, Layers3 } from "lucide-react";
import { useAuth } from "@/lib/auth-context";
import { DataState } from "@/components/ui/DataState";

type Point = { timestamp: string; close: number; data_status?: string; source?: string };
type Quote = { price: number; data_status: string; source?: string; currency?: string };
const money = (value: number) => new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", maximumFractionDigits: 2 }).format(value);
const companies = [{ symbol: "TATASTEEL", name: "Tata Steel" }, { symbol: "RELIANCE", name: "Reliance" }, { symbol: "TCS", name: "TCS" }];

export function OverviewMarketChart() {
  const [symbol, setSymbol] = useState("TATASTEEL");
  const [period, setPeriod] = useState("1M");
  const [attempt, setAttempt] = useState(0);
  const [state, setState] = useState<{ key: string; points: Point[]; quote: Quote | null; error: string }>({ key: "", points: [], quote: null, error: "" });
  const [selected, setSelected] = useState<number | null>(null);
  const key = `${symbol}-${period}-${attempt}`;
  useEffect(() => {
    const controller = new AbortController();
    const signal = AbortSignal.any([controller.signal, AbortSignal.timeout(15000)]);
    Promise.all([
      fetch(`/api/v1/stocks/${symbol}/prices?timeframe=${period}`, { signal }).then(async response => { if (!response.ok) throw new Error(); return response.json(); }),
      fetch(`/api/v1/stocks/${symbol}/quote`, { signal }).then(async response => response.ok ? response.json() : null).catch(() => null),
    ]).then(([points, quote]) => {
      if (!Array.isArray(points) || !points.every(point => point && Number.isFinite(point.close) && point.close > 0 && Number.isFinite(Date.parse(point.timestamp)))) throw new Error();
      if (!controller.signal.aborted) setState({ key, points: points.slice(-1000), quote: quote && Number.isFinite(quote.price) && typeof quote.data_status === "string" ? quote : null, error: "" });
    }).catch(() => { if (!controller.signal.aborted) setState({ key, points: [], quote: null, error: "Price history is unavailable from the selected provider." }); });
    return () => controller.abort();
  }, [symbol, period, key]);
  const loading = state.key !== key;
  const points = loading ? [] : state.points;
  const point = points[selected === null ? points.length - 1 : Math.min(selected, points.length - 1)];
  const first = points[0];
  const last = points[points.length - 1];
  const change = first && last ? (last.close / first.close - 1) * 100 : null;
  const minimum = points.length ? Math.min(...points.map(item => item.close)) : 0;
  const maximum = points.length ? Math.max(...points.map(item => item.close)) : 0;
  const spread = maximum - minimum || maximum * .01 || 1;
  const coordinate = (index: number) => `${20 + index / Math.max(1, points.length - 1) * 720},${210 - ((points[index].close - minimum) / spread) * 170}`;
  const path = points.map((_, index) => `${index ? "L" : "M"}${coordinate(index)}`).join(" ");
  const source = points[0]?.source || state.quote?.source || "Selected market provider";
  const status = points[0]?.data_status || state.quote?.data_status || "Source status unavailable";
  return <section aria-labelledby="market-pulse-heading" className="workspace-panel min-w-0 overflow-hidden">
    <div className="flex flex-wrap items-center justify-between gap-4 border-b border-border px-5 py-5 sm:px-6">
      <div><p className="eyebrow mb-1">The research view</p><h2 id="market-pulse-heading" className="workspace-heading">Market pulse</h2></div>
      <label className="text-xs text-txt-muted"><span className="sr-only">Focus instrument</span><select aria-label="Focus instrument" value={symbol} onChange={event => { setSymbol(event.target.value); setSelected(null); }} className="max-w-full rounded-lg border border-border bg-surface-main px-3 py-2 text-sm font-medium text-txt-primary">{companies.map(item => <option key={item.symbol} value={item.symbol}>{item.name} · NSE</option>)}</select></label>
    </div>
    <div className="px-5 pt-5 sm:px-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div><p className="text-xs text-txt-muted">{symbol} <span className="mx-1">/</span> Historical closing price</p><p className="mt-2 font-numeric text-[30px] font-semibold tracking-tight">{loading ? "—" : point ? money(point.close) : "Unavailable"}</p><p className={`mt-2 text-xs font-medium ${change === null ? "text-txt-muted" : change < 0 ? "text-financial-loss" : "text-financial-profit"}`}>{change === null ? "Waiting for source data" : `${change >= 0 ? "+" : ""}${change.toFixed(2)}% over displayed history`}</p></div>
        <div className="flex gap-1 rounded-lg bg-surface-elevated p-1" aria-label="Chart period">{["1W", "1M", "3M", "1Y"].map(value => <button key={value} aria-pressed={period === value} onClick={() => { setPeriod(value); setSelected(null); }} className={`rounded-md px-2.5 py-1.5 text-xs font-semibold ${period === value ? "bg-surface-card text-txt-primary shadow-sm" : "text-txt-muted hover:text-txt-primary"}`}>{value}</button>)}</div>
      </div>
      <div className="mt-4 min-h-[230px]">
        {loading ? <DataState loading title="Loading price history…" /> : state.error || points.length < 2 ? <DataState title="Price history unavailable" description={state.error || "At least two source observations are needed to draw a chart."} onRetry={() => setAttempt(value => value + 1)} /> : <>
          <svg viewBox="0 0 760 235" role="img" aria-label={`${symbol} historical closing prices, ${points.length} source observations`} className="h-[230px] w-full" preserveAspectRatio="none">
            {[40, 95, 150, 210].map(y => <line key={y} x1="20" x2="740" y1={y} y2={y} stroke="var(--border)" strokeDasharray="3 6" />)}
            <path d={path} fill="none" stroke="var(--brand-primary)" strokeWidth="2.5" vectorEffect="non-scaling-stroke" />
          </svg>
          <div className="flex justify-between text-xs text-txt-muted"><span>{new Date(first.timestamp).toLocaleDateString("en-IN", { day: "numeric", month: "short" })}</span><span>{new Date(last.timestamp).toLocaleDateString("en-IN", { day: "numeric", month: "short" })}</span></div>
          <label className="mt-3 flex items-center gap-3 text-xs text-txt-muted"><span className="shrink-0">Inspect history</span><input aria-label="Inspect historical observation" type="range" min="0" max={points.length - 1} value={selected ?? points.length - 1} onChange={event => setSelected(Number(event.target.value))} className="min-w-0 flex-1 accent-brand-primary" /><span>{point && new Date(point.timestamp).toLocaleDateString("en-IN", { day: "numeric", month: "short" })}</span></label>
        </>}
      </div>
      <div className="my-5 flex flex-wrap items-center justify-between gap-3 border-t border-border pt-4"><p className="max-w-[75%] text-xs leading-relaxed text-txt-muted">{loading ? "Loading source…" : `${status} · ${source}`}</p><Link href={`/stocks/${symbol}`} className="workspace-link">Full research <ArrowUpRight aria-hidden="true" className="h-3.5 w-3.5" /></Link></div>
    </div>
  </section>;
}

export function OverviewAccount() {
  const { user, accessToken, loading } = useAuth();
  const [snapshot, setSnapshot] = useState<{ owner: string; balance: number; reserved: number; total: number | null; holdings: number | null } | null>(null);
  useEffect(() => {
    if (!accessToken || !user) return;
    const controller = new AbortController();
    const signal = AbortSignal.any([controller.signal, AbortSignal.timeout(12000)]);
    Promise.all([
      fetch("/api/v1/wallet/balance", { signal }).then(async response => { if (!response.ok) throw new Error(); return response.json(); }),
      fetch("/api/v1/portfolio", { signal }).then(async response => response.ok ? response.json() : null).catch(() => null),
    ]).then(([wallet, portfolio]) => {
      if (!Number.isSafeInteger(wallet.available_paise) || !Number.isSafeInteger(wallet.reserved_paise)) throw new Error();
      const total = Number.isFinite(portfolio?.current_value_rupees) && Number.isFinite(portfolio?.wallet_balance_rupees) ? portfolio.current_value_rupees + portfolio.wallet_balance_rupees : null;
      if (!controller.signal.aborted) setSnapshot({ owner: user.id, balance: wallet.available_paise, reserved: wallet.reserved_paise, total, holdings: Number.isSafeInteger(portfolio?.holdings_count) ? portfolio.holdings_count : null });
    }).catch(() => { if (!controller.signal.aborted) setSnapshot(null); });
    return () => controller.abort();
  }, [accessToken, user]);
  const owned = user && snapshot?.owner === user.id ? snapshot : null;
  return <section aria-labelledby="paper-account-heading" className="workspace-panel flex flex-col justify-between gap-6 p-5 sm:p-6 lg:flex-row lg:items-center">
    <div><p className="eyebrow mb-1">Virtual funds only</p><h2 id="paper-account-heading" className="workspace-heading">{user ? "Paper portfolio" : "Your research, in one place"}</h2><p className="mt-1 text-xs text-txt-muted">{loading ? "Verifying your account..." : user ? "Owned balances and simulated holdings." : "Follow companies and practice with a private paper account."}</p></div>
    {user && <dl className="flex flex-wrap items-end gap-x-7 gap-y-4 font-numeric">
      <div><dt className="text-xs text-txt-muted">Account value</dt><dd className="financial-value">{owned?.total != null ? money(owned.total) : "Unavailable"}</dd></div>
      <div><dt className="text-xs text-txt-muted">Available virtual cash</dt><dd className="text-xl font-semibold">{owned ? money(owned.balance / 100) : "Unavailable"}</dd></div>
      <div className="hidden sm:block"><dt className="text-xs text-txt-muted">Reserved</dt><dd className="text-xl font-semibold">{owned ? money(owned.reserved / 100) : "Unavailable"}</dd></div>
      <div className="hidden xl:block"><dt className="text-xs text-txt-muted">Holdings</dt><dd className="text-xl font-semibold">{owned?.holdings ?? "Unavailable"}</dd></div>
    </dl>}
    <Link href={user ? "/portfolio" : "/register"} className="workspace-button shrink-0">{user ? "Open portfolio" : "Create your workspace"}<ArrowUpRight aria-hidden="true" className="h-4 w-4" /></Link>
  </section>;
}

export function OverviewWatchlist() {
  const { user, accessToken } = useAuth();
  const [state, setState] = useState<{ owner: string; lists: { id: string; name: string; items: { id: string; instrument: { symbol: string; company_name: string; exchange: string } }[] }[] } | null>(null);
  const [error, setError] = useState(false);
  useEffect(() => {
    if (!user || !accessToken) return;
    const controller = new AbortController();
    fetch("/api/v1/watchlists", { signal: AbortSignal.any([controller.signal, AbortSignal.timeout(12000)]) }).then(async response => { if (!response.ok) throw new Error(); return response.json(); }).then(lists => {
      if (!Array.isArray(lists) || !lists.every(list => Array.isArray(list.items))) throw new Error();
      if (!controller.signal.aborted) { setState({ owner: user.id, lists }); setError(false); }
    }).catch(() => { if (!controller.signal.aborted) setError(true); });
    return () => controller.abort();
  }, [user, accessToken]);
  const list = user && state?.owner === user.id ? state.lists[0] : null;
  return <section aria-labelledby="overview-watchlist-heading" className="workspace-panel p-5 sm:p-6">
    <div className="flex items-center justify-between gap-3"><h2 id="overview-watchlist-heading" className="workspace-heading">Watchlist</h2><Link href="/watchlists" className="workspace-link">Manage</Link></div>
    {list?.items.length ? <ul className="mt-4 divide-y divide-border">{list.items.slice(0, 4).map(item => <li key={item.id}><Link href={`/stocks/${encodeURIComponent(item.instrument.symbol + (item.instrument.exchange === "BSE" ? ".BO" : ""))}`} className="flex items-center justify-between gap-3 py-3"><span className="min-w-0"><span className="block text-sm font-medium">{item.instrument.symbol}<span className="ml-2 text-xs text-txt-muted">{item.instrument.exchange}</span></span><span className="block truncate text-xs text-txt-muted">{item.instrument.company_name}</span></span><ChevronRight className="h-4 w-4 shrink-0 text-txt-muted" /></Link></li>)}</ul> : <div className="py-6 text-center"><Layers3 className="mx-auto mb-3 h-6 w-6 text-txt-muted" /><p className="text-sm font-medium">{error ? "Watchlist unavailable" : user ? "No companies followed yet" : "Keep your companies close"}</p><p className="mt-2 text-xs text-txt-muted">{error ? "Your saved companies remain available when the connection recovers." : "Organize a personal watchlist to return to your research."}</p><Link href={user ? "/watchlists" : "/login"} className="secondary-button mt-4 w-full">{user ? "Create watchlist" : "Sign in to save companies"}</Link></div>}
  </section>;
}

export function ResearchDesk() {
  return <section className="workspace-panel p-5 sm:p-6"><div className="mb-3 flex items-center justify-between"><h2 className="workspace-heading">Your research desk</h2><Layers3 aria-hidden="true" className="h-4 w-4 text-txt-muted" /></div><p className="mb-2 text-xs text-txt-muted">Move from an idea to a clearer view.</p>{[{ href: "/watchlists", name: "Follow your companies", detail: "Organize a personal watchlist", icon: ArrowDownLeft }, { href: "/screener", name: "Find your next idea", detail: "Screen with the metrics that matter", icon: ArrowUpRight }, { href: "/reports", name: "Keep your perspective", detail: "Save research and source snapshots", icon: Layers3 }].map(({ href, name, detail, icon: Icon }) => <Link href={href} key={href} className="group flex items-center gap-3 border-b border-border py-4 last:border-0 last:pb-0"><span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-surface-elevated text-brand-bright"><Icon aria-hidden="true" className="h-4 w-4" /></span><span className="min-w-0 flex-1"><span className="block text-xs font-semibold">{name}</span><span className="mt-1 block text-xs leading-relaxed text-txt-muted">{detail}</span></span><ChevronRight aria-hidden="true" className="h-4 w-4 text-txt-muted transition-transform group-hover:translate-x-0.5" /></Link>)}</section>;
}
