"use client";
import { FormEvent, useEffect, useState } from "react";
import { useAuth } from "@/lib/auth-context";
import { researchRequest } from "@/lib/research-api";

export function ResearchPreferences() {
  const { accessToken } = useAuth(); const [data, setData] = useState<{ home_view: string; news_sort: string; statement_scope: string; default_horizon: number } | null>(null); const [message, setMessage] = useState(""); const [busy, setBusy] = useState(false);
  useEffect(() => { if (accessToken) void researchRequest<typeof data>("/documents/preferences", accessToken).then(setData).catch(cause => setMessage(String(cause))); }, [accessToken]);
  async function save(event: FormEvent) { event.preventDefault(); if (!accessToken || !data) return; setBusy(true); try { await researchRequest("/documents/preferences", accessToken, "PUT", data); setMessage("Research defaults saved."); } catch (cause) { setMessage(String(cause)); } finally { setBusy(false); } }
  return <section className="space-y-4 rounded-md border border-border p-5"><h2 className="font-semibold">Research defaults</h2>{message && <p role="status" className="text-sm">{message}</p>}{data ? <form onSubmit={save} className="grid gap-4 sm:grid-cols-2">{([ ["home_view", "Preferred workspace", ["overview", "watchlists", "portfolio"]], ["news_sort", "News order", ["newest", "oldest"]], ["statement_scope", "Default statement scope", ["consolidated", "standalone"]], ["default_horizon", "Default prediction sessions", ["1", "5", "20"]] ] as const).map(([key, label, options]) => <label key={key} className="text-xs">{label}<select value={data[key]} onChange={event => setData({ ...data, [key]: key === "default_horizon" ? Number(event.target.value) : event.target.value })} className="mt-1 block w-full rounded-md border border-border bg-surface-main p-2 text-sm">{options.map(option => <option key={option}>{option}</option>)}</select></label>)}<button disabled={busy} className="rounded-md border border-border p-2 text-sm">Save research defaults</button></form> : <p className="text-sm text-txt-muted">Research defaults loading. Reopen this page to retry a failed request.</p>}</section>;
}
