"use client";
import { FormEvent, useCallback, useEffect, useState } from "react";
import { useAuth } from "@/lib/auth-context";
import { researchRequest } from "@/lib/research-api";

interface Fees { version: number; flat_paise: number; basis_points: number; methodology: string }
interface Intent { id: string; symbol: string; side: string; quantity: number; limit_price_paise: number; reserved_paise: number; status: string; order_id: string | null }
interface Observation { id: string; created_at: string; equity_paise: number; cash_paise: number; holdings_value_paise: number; methodology: string; positions: { data_status: string }[] }
interface Execution { id: string; symbol: string; order_type: string; quantity: number; fee_paise: number | null; cash_delta_paise: number | null; provenance: { source?: string; data_status?: string } | null }
interface Balance { balance_paise: number; reserved_paise: number; available_paise: number }
const rupees = (paise: number) => (paise / 100).toLocaleString("en-IN", { style: "currency", currency: "INR" });

export function VirtualOrderBook({ onFilled }: { onFilled: () => void }) {
  const { accessToken, refreshSession, user } = useAuth();
  const [fees, setFees] = useState<Fees | null>(null);
  const [intents, setIntents] = useState<Intent[]>([]);
  const [observations, setObservations] = useState<Observation[]>([]);
  const [balance, setBalance] = useState<Balance | null>(null);
  const [executions, setExecutions] = useState<Execution[]>([]);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);
  const input = "mt-1 block w-full rounded-md border border-border bg-surface-main p-2 text-sm";
  const load = useCallback(async () => {
    if (!accessToken) return;
    const [schedule, book, history, wallet, fills] = await Promise.all([
      researchRequest<Fees>("/orders/fees", accessToken), researchRequest<Intent[]>("/orders/limits", accessToken),
      researchRequest<Observation[]>("/portfolio/snapshots", accessToken), researchRequest<Balance>("/wallet/balance", accessToken),
      researchRequest<Execution[]>("/orders", accessToken),
    ]);
    setFees(schedule); setIntents(book); setObservations(history); setBalance(wallet);
    setExecutions(fills);
  }, [accessToken]);
  useEffect(() => { let active = true; void Promise.resolve().then(load).catch(cause => { if (active) setError(cause instanceof Error ? cause.message : "Order book unavailable"); }).finally(() => { if (active) setLoading(false); }); return () => { active = false; }; }, [load]);
  async function action(path: string, method = "POST", body?: unknown) {
    if (!accessToken) return;
    setBusy(true); setError(""); setMessage("");
    try {
      const result = await researchRequest<{ notice?: string; intent?: Intent }>(path, accessToken, method, body);
      setMessage(result.notice || "Saved.");
      await load();
      if (result.intent?.status === "FILLED") { await refreshSession().catch(() => {}); onFilled(); }
    } catch (cause) { setError(cause instanceof Error ? cause.message : "Action unavailable. Retry with the same intent."); }
    finally { setBusy(false); }
  }
  async function create(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    const payload = { symbol: String(data.get("symbol")).trim().toUpperCase(), exchange: data.get("exchange"), side: data.get("side"),
      quantity: Number(data.get("quantity")), limit_price_paise: Math.round(Number(data.get("limit")) * 100) };
    const fingerprint = JSON.stringify(payload);
    const storageKey = `smartstock_limit:${user?.id}:${fingerprint}`;
    let key = sessionStorage.getItem(storageKey);
    if (!key) { key = crypto.randomUUID(); sessionStorage.setItem(storageKey, key); }
    if (!accessToken) return;
    setBusy(true); setError(""); setMessage("");
    try {
      const created = await researchRequest<Intent>("/orders/limits", accessToken, "POST", { ...payload, client_key: key });
      sessionStorage.removeItem(storageKey);
      setMessage(created.status === "PENDING" ? "Limit intent saved. Its reservation is active; evaluation is explicit." : `Original intent is ${created.status}; its reservation is no longer active.`);
      await load();
    } catch (cause) { setError(cause instanceof Error ? cause.message : "Creation unavailable. Retry retains the same key."); }
    finally { setBusy(false); }
  }
  async function retry() { setLoading(true); setError(""); try { await load(); } catch (cause) { setError(cause instanceof Error ? cause.message : "Order book unavailable"); } finally { setLoading(false); } }
  return <section className="space-y-5 rounded-md border border-border bg-surface-card p-5">
    <div className="flex flex-wrap items-center justify-between gap-3"><h2 className="text-lg font-semibold">Virtual order book</h2><button disabled={busy || loading} onClick={retry} className="rounded-md border border-border px-3 py-2 text-xs">Refresh order book</button></div>
    <p className="text-xs text-txt-muted">Private paper trading. Limit intents reserve cash or shares and fill only when you evaluate a qualifying quote. No broker routing or automatic market monitoring. Real quotes must be timestamped within 15 minutes; development fixtures stay labelled.</p>
    {loading && <p role="status" className="text-sm">Loading order book...</p>}
    {error && <div role="alert" className="text-sm"><p>{error}</p><button onClick={retry} className="mt-2 underline">Retry order book</button></div>}
    {message && <p role="status" className="break-words text-sm">{message}</p>}
    {balance && <p className="text-sm">Cash {rupees(balance.balance_paise)} · Reserved {rupees(balance.reserved_paise)} · Available {rupees(balance.available_paise)}</p>}
    {fees && <details className="border-t border-border pt-4"><summary className="cursor-pointer text-sm font-medium">Simulation charges · version {fees.version}</summary><p className="mt-2 text-xs text-txt-muted">{fees.methodology} Pending intents retain the schedule saved at placement. Existing orders retain their original charges.</p><form onSubmit={event => { event.preventDefault(); const data = new FormData(event.currentTarget); void action("/orders/fees", "PUT", { flat_paise: Number(data.get("flat")), basis_points: Number(data.get("bps")) }); }} className="mt-3 grid items-end gap-3 sm:grid-cols-3"><label className="text-xs">Flat fee (paise)<input key={`flat-${fees.version}`} name="flat" type="number" min={0} max={1000000} step={1} defaultValue={fees.flat_paise} required className={input} /></label><label className="text-xs">Fee basis points (100 = 1%)<input key={`bps-${fees.version}`} name="bps" type="number" min={0} max={1000} step={1} defaultValue={fees.basis_points} required className={input} /></label><button disabled={busy} className="rounded-md border border-border px-3 py-2 text-sm">Save simulation charges</button></form></details>}
    <form onSubmit={create} className="grid items-end gap-3 border-t border-border pt-4 sm:grid-cols-2 lg:grid-cols-3"><label className="text-xs">Limit symbol<input name="symbol" maxLength={20} required className={input} /></label><label className="text-xs">Limit exchange<select name="exchange" className={input}><option>NSE</option><option>BSE</option></select></label><label className="text-xs">Limit side<select name="side" className={input}><option value="BUY">Buy</option><option value="SELL">Sell</option></select></label><label className="text-xs">Limit quantity<input name="quantity" type="number" min={1} max={1000000} step={1} defaultValue={1} required className={input} /></label><label className="text-xs">Limit price (INR)<input name="limit" type="number" min="0.01" step="0.01" required className={input} /></label><button disabled={busy || loading || !fees} className="rounded-md bg-brand-primary px-4 py-2 text-sm text-white disabled:opacity-50">Reserve limit intent</button></form>
    {!loading && !error && !intents.length && <p className="text-sm text-txt-muted">No limit intents yet.</p>}
    {intents.map(row => <article key={row.id} className="space-y-2 border-t border-border pt-3 text-sm"><p>{row.side} {row.quantity} {row.symbol} · Limit {rupees(row.limit_price_paise)} · {row.status}</p><p className="text-xs text-txt-muted">Cash reservation {rupees(row.status === "PENDING" ? row.reserved_paise : 0)}{row.side === "SELL" && row.status === "PENDING" ? ` · ${row.quantity} shares reserved` : ""}</p>{row.status === "PENDING" && <div className="flex flex-wrap gap-3"><button disabled={busy} onClick={() => action(`/orders/limits/${row.id}/evaluate`)} className="rounded-md border border-border px-3 py-2 text-xs">Evaluate {row.symbol}</button><button disabled={busy} onClick={() => action(`/orders/limits/${row.id}/cancel`)} className="rounded-md border border-border px-3 py-2 text-xs">Cancel {row.symbol} intent</button></div>}</article>)}
    <div className="space-y-3 border-t border-border pt-4"><h3 className="font-medium">Recorded executions</h3>{!executions.length && <p className="text-sm text-txt-muted">No virtual executions yet.</p>}{executions.slice(0, 20).map(row => <article key={row.id} className="space-y-1 text-xs"><p>{row.order_type} {row.quantity} {row.symbol} · Charges {row.fee_paise == null ? "Not recorded on legacy order" : rupees(row.fee_paise)} · Cash movement {row.cash_delta_paise == null ? "Not recorded" : rupees(row.cash_delta_paise)}</p><p className="break-words text-txt-muted">{row.provenance?.source || "Source not recorded"} · {row.provenance?.data_status || "UNKNOWN"}</p></article>)}</div>
    <div className="space-y-3 border-t border-border pt-4"><div className="flex flex-wrap items-center justify-between gap-3"><h3 className="font-medium">Saved equity observations</h3><button disabled={busy || loading} onClick={() => action("/portfolio/snapshots")} className="rounded-md border border-border px-3 py-2 text-xs">Save equity observation</button></div><p className="text-xs text-txt-muted">Current cash plus valued holdings. Includes reserved cash. Observations do not establish cash-flow-adjusted performance.</p>{!observations.length && <p className="text-sm text-txt-muted">No equity observations saved.</p>}{observations.slice(0, 10).map(row => <p key={row.id} className="text-xs">{new Date(row.created_at).toLocaleString()} · Equity {rupees(row.equity_paise)} · Cash {rupees(row.cash_paise)} · Holdings {rupees(row.holdings_value_paise)} · {[...new Set(row.positions.map(position => position.data_status))].join(", ") || "Cash only"}</p>)}</div>
  </section>;
}
