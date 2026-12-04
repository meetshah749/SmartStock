"use client";

import { FormEvent, useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { ArrowUpRight, Bookmark, Plus, Trash2 } from "lucide-react";
import { ProtectedRoute } from "@/components/auth/ProtectedRoute";
import { DataState } from "@/components/ui/DataState";
import { useAuth } from "@/lib/auth-context";
import { watchlistRequest, type Watchlist } from "@/lib/watchlists";

function WatchlistContent() {
  const { accessToken } = useAuth();
  const [lists, setLists] = useState<Watchlist[]>([]);
  const [selectedId, setSelectedId] = useState("");
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [query, setQuery] = useState("");
  const [sort, setSort] = useState("symbol");
  const [confirmDelete, setConfirmDelete] = useState(false);
  const selected = lists.find(list => list.id === selectedId) || lists[0];
  const load = useCallback(async () => {
    if (!accessToken) return;
    try { setLists(await watchlistRequest<Watchlist[]>(accessToken)); setError(""); }
    catch (cause) { setError(cause instanceof Error ? cause.message : "Could not load watchlists."); }
    finally { setLoading(false); }
  }, [accessToken]);
  useEffect(() => { void Promise.resolve().then(load); }, [load]);

  async function mutate(path: string, method: string, body?: unknown) {
    if (!accessToken) return false;
    setBusy(true); setError(""); setMessage("");
    try { await watchlistRequest(accessToken, path, method, body); await load(); return true; }
    catch (cause) { setError(cause instanceof Error ? cause.message : "Could not update watchlist."); return false; }
    finally { setBusy(false); }
  }
  async function create(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); const form = event.currentTarget;
    if (await mutate("", "POST", { name: String(new FormData(form).get("name") || "") })) { form.reset(); setMessage("Watchlist created."); }
  }
  const members = [...(selected?.items || [])].filter(item => `${item.instrument.symbol} ${item.instrument.company_name} ${item.instrument.exchange}`.toLowerCase().includes(query.toLowerCase())).sort((a, b) => sort === "company" ? a.instrument.company_name.localeCompare(b.instrument.company_name) : a.instrument.symbol.localeCompare(b.instrument.symbol));
  return <div className="space-y-6">
    <div><p className="eyebrow mb-2">Workspace</p><h1 className="text-2xl font-semibold">Watchlists</h1><p className="mt-2 text-sm text-txt-muted">Keep companies together and return to their research. Saved membership persists independently of quote availability.</p></div>
    <form onSubmit={create} className="flex flex-wrap items-end gap-3">
      <label className="min-w-0 flex-1 text-xs text-txt-secondary">New watchlist name<input name="name" required maxLength={80} placeholder="e.g. Long-term research" className="mt-2 block h-10 w-full rounded-md border border-border bg-surface-card px-3 text-sm" /></label>
      <button disabled={busy} className="inline-flex h-10 items-center gap-2 rounded-md bg-brand-primary px-4 text-sm text-white disabled:opacity-50"><Plus className="h-4 w-4" />Create watchlist</button>
    </form>
    {error && <DataState title="Watchlist action unavailable" description={error} onRetry={load} />}
    {message && <p role="status" className="text-sm text-txt-secondary">{message}</p>}
    {loading ? <DataState loading title="Loading watchlists..." /> : lists.length === 0 ? <div className="rounded-md border border-border p-6"><Bookmark className="mb-3 h-5 w-5 text-txt-muted" /><h2 className="font-medium">Your research starts here</h2><p className="mt-2 text-sm text-txt-muted">Create a watchlist, then save companies from a stock research page.</p><Link href="/stocks" className="mt-4 inline-flex text-sm text-brand-bright hover:underline">Browse companies</Link></div> : <>
      <div aria-label="Your watchlists" className="flex flex-wrap gap-2">{lists.map(list => <button key={list.id} onClick={() => { setSelectedId(list.id); setConfirmDelete(false); }} aria-pressed={selected?.id === list.id} className="rounded-md border border-border px-3 py-2 text-sm aria-pressed:bg-surface-elevated">{list.name} <span className="ml-1 text-txt-muted">{list.items.length}</span></button>)}</div>
      {selected && <section className="space-y-4 rounded-md border border-border bg-surface-card p-4 sm:p-5">
        <div className="flex flex-wrap items-center justify-between gap-3"><h2 className="text-lg font-semibold">{selected.name}</h2><button disabled={busy} onClick={() => setConfirmDelete(true)} className="inline-flex items-center gap-2 text-xs text-txt-muted hover:text-txt-primary"><Trash2 className="h-4 w-4" />Delete watchlist</button></div>
        {confirmDelete && <div role="alert" className="rounded-md border border-border p-4 text-sm"><p>Delete “{selected.name}” and its saved membership?</p><div className="mt-3 flex gap-3"><button disabled={busy} onClick={async () => { if (await mutate(`/${selected.id}`, "DELETE")) { setConfirmDelete(false); setSelectedId(""); setMessage("Watchlist deleted."); } }} className="rounded-md border border-border px-3 py-2">Confirm delete</button><button onClick={() => setConfirmDelete(false)} className="text-txt-muted">Keep watchlist</button></div></div>}
        <form key={selected.id} onSubmit={async event => { event.preventDefault(); const name = String(new FormData(event.currentTarget).get("name") || ""); if (await mutate(`/${selected.id}`, "PATCH", { name })) setMessage("Watchlist renamed."); }} className="flex flex-wrap items-end gap-2"><label className="min-w-0 flex-1 text-xs text-txt-muted">Watchlist name<input name="name" defaultValue={selected.name} required maxLength={80} className="mt-1 block h-9 w-full rounded-md border border-border bg-surface-main px-3 text-sm" /></label><button disabled={busy} className="h-9 rounded-md border border-border px-3 text-xs">Rename watchlist</button></form>
        <div className="flex flex-wrap gap-3"><label className="min-w-0 flex-1 text-xs text-txt-muted">Filter companies<input value={query} onChange={event => setQuery(event.target.value)} className="mt-1 block h-9 w-full rounded-md border border-border bg-surface-main px-3 text-sm" /></label><label className="text-xs text-txt-muted">Sort by<select value={sort} onChange={event => setSort(event.target.value)} className="mt-1 block h-9 rounded-md border border-border bg-surface-main px-2 text-sm"><option value="symbol">Symbol</option><option value="company">Company</option></select></label></div>
        {!members.length ? <p className="py-5 text-sm text-txt-muted">{selected.items.length ? "No companies match this filter." : "No companies saved yet. Open a stock and choose Save to watchlist."}</p> : <ul className="divide-y divide-border">{members.map(member => <li key={member.id} className="flex items-center justify-between gap-3 py-4"><Link href={`/stocks/${encodeURIComponent(member.instrument.symbol + (member.instrument.exchange === "BSE" ? ".BO" : ""))}`} className="min-w-0 flex-1"><span className="text-sm font-semibold">{member.instrument.symbol} <span className="text-xs font-normal text-txt-muted">{member.instrument.exchange}</span></span><span className="mt-1 block truncate text-xs text-txt-muted">{member.instrument.company_name}</span><span className="mt-1 block text-[10px] text-txt-muted">Metadata: {member.instrument.metadata_source}</span></Link><ArrowUpRight className="h-4 w-4 text-txt-muted" /><button disabled={busy} aria-label={`Remove ${member.instrument.symbol}`} onClick={() => void mutate(`/${selected.id}/items/${member.id}`, "DELETE")} className="icon-button"><Trash2 className="h-4 w-4" /></button></li>)}</ul>}
        <Link href="/stocks" className="inline-flex text-sm text-brand-bright hover:underline">Find another company</Link>
      </section>}
    </>}
  </div>;
}

export default function WatchlistsPage() { return <ProtectedRoute><WatchlistContent /></ProtectedRoute>; }
