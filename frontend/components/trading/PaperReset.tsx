"use client";
import { FormEvent, useState } from "react";
import { useAuth } from "@/lib/auth-context";
import { researchRequest } from "@/lib/research-api";

export function PaperReset({ onReset }: { onReset: () => void }) {
  const { accessToken, user, refreshSession } = useAuth(); const [confirmation, setConfirmation] = useState(""); const [busy, setBusy] = useState(false); const [message, setMessage] = useState("");
  async function reset(event: FormEvent) {
    event.preventDefault(); if (!accessToken || !user) return;
    setBusy(true); setMessage(""); const storageKey = `smartstock_reset:${user.id}`;
    let key = sessionStorage.getItem(storageKey); if (!key) { key = crypto.randomUUID(); sessionStorage.setItem(storageKey, key); }
    try { const result = await researchRequest<{ notice: string }>("/portfolio/reset", accessToken, "POST", { confirmation, client_key: key }); sessionStorage.removeItem(storageKey); setMessage(result.notice); setConfirmation(""); await refreshSession().catch(() => {}); onReset(); }
    catch (cause) { setMessage(cause instanceof Error ? cause.message : "Reset unavailable; retry preserves its client key."); }
    finally { setBusy(false); }
  }
  return <details className="rounded-md border border-border p-5"><summary className="cursor-pointer text-sm font-semibold">Reset virtual account</summary><p className="mt-3 text-xs text-txt-muted">This clears active positions, cancels pending intents and sets virtual cash to INR 500. Previous positions and costs are archived in Reports; historical orders, trades and the ledger remain. No real broker order is sent. A new performance period starts.</p><form onSubmit={reset} className="mt-4 space-y-3"><label className="block text-xs">Type RESET VIRTUAL ACCOUNT to confirm<input value={confirmation} onChange={event => setConfirmation(event.target.value)} required className="mt-1 block w-full rounded-md border border-border bg-surface-main p-2 text-sm" /></label><button disabled={busy || confirmation !== "RESET VIRTUAL ACCOUNT"} className="rounded-md border border-financial-loss px-3 py-2 text-sm disabled:opacity-50">Archive and reset paper account</button></form>{message && <p role="status" className="mt-3 text-sm">{message}</p>}</details>;
}
