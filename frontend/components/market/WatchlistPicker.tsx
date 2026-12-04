"use client";
import { FormEvent, useState } from "react";
import Link from "next/link";
import { Bookmark } from "lucide-react";
import { useAuth } from "@/lib/auth-context";
import { watchlistRequest, type Watchlist } from "@/lib/watchlists";

export function WatchlistPicker({ symbol, exchange }: { symbol: string; exchange: string }) {
  const { accessToken } = useAuth();
  const [lists, setLists] = useState<Watchlist[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  async function load() { if (!accessToken) return; setBusy(true); try { setLists(await watchlistRequest<Watchlist[]>(accessToken)); setError(""); } catch (cause) { setError(cause instanceof Error ? cause.message : "Could not load watchlists."); } finally { setBusy(false); } }
  async function save(listId: string) {
    if (!accessToken) return;
    setBusy(true); setMessage("");
    try { await watchlistRequest(accessToken, `/${listId}/items`, "POST", { symbol, exchange }); setMessage(`${symbol} saved to watchlist.`); setError(""); }
    catch (cause) { setError(cause instanceof Error ? cause.message : "Could not save company."); }
    finally { setBusy(false); }
  }
  async function create(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); if (!accessToken) return;
    const form = event.currentTarget; setBusy(true);
    try { const list = await watchlistRequest<Watchlist>(accessToken, "", "POST", { name: String(new FormData(form).get("name") || "") }); await load(); await save(list.id); form.reset(); }
    catch (cause) { setError(cause instanceof Error ? cause.message : "Could not create watchlist."); }
    finally { setBusy(false); }
  }
  return <details onToggle={event => { if (event.currentTarget.open) void load(); }} className="rounded-md border border-border bg-surface-card p-3">
    <summary className="cursor-pointer text-sm font-medium"><Bookmark className="mr-2 inline h-4 w-4" />Save to watchlist</summary>
    <div className="mt-4 space-y-3">
      {!accessToken ? <Link href="/login" className="text-sm text-brand-bright hover:underline">Log in to save companies</Link> : <>
        {error && <p role="alert" className="text-sm">{error} <button onClick={load} className="text-brand-bright">Retry</button></p>}
        {message && <p role="status" className="text-sm">{message}</p>}
        {lists.map(list => <button disabled={busy} key={list.id} onClick={() => void save(list.id)} className="mr-2 rounded-md border border-border px-3 py-2 text-xs disabled:opacity-50">Save to {list.name}</button>)}
        {!lists.length && !busy && <p className="text-xs text-txt-muted">Create your first watchlist and save this company.</p>}
        <form onSubmit={create} className="flex flex-wrap items-end gap-2"><label className="min-w-0 flex-1 text-xs text-txt-muted">New watchlist name<input name="name" required maxLength={80} className="mt-1 block h-9 w-full rounded-md border border-border bg-surface-main px-3 text-sm" /></label><button disabled={busy} className="h-9 rounded-md border border-border px-3 text-xs disabled:opacity-50">Create and save</button></form>
        <Link href="/watchlists" className="block text-xs text-brand-bright hover:underline">Manage watchlists</Link>
      </>}
    </div>
  </details>;
}
