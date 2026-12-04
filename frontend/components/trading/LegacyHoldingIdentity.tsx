"use client";
import { useState } from "react";
import { useAuth } from "@/lib/auth-context";
import { researchRequest } from "@/lib/research-api";

export function LegacyHoldingIdentity({ holdings, onResolved }: { holdings: { id: string; symbol: string; identity_status?: string }[]; onResolved: () => void }) {
  const { accessToken } = useAuth(); const [exchange, setExchange] = useState<Record<string, string>>({}); const [error, setError] = useState("");
  const unresolved = holdings.filter(row => row.identity_status === "LEGACY_UNRESOLVED");
  if (!unresolved.length) return null;
  return <section className="space-y-3 rounded-md border border-border p-5"><h2 className="font-semibold">Confirm legacy position identities</h2><p className="text-xs text-txt-muted">These older positions do not record a confirmed exchange. Select the venue from your original records before trading them. Costs and quantities are preserved; historical orders are not rewritten.</p>{error && <p role="alert">{error}</p>}{unresolved.map(row => <div key={row.id} className="flex flex-wrap items-end gap-3 text-sm"><span>{row.symbol}</span><label className="text-xs">Confirmed exchange for {row.symbol}<select value={exchange[row.id] || ""} onChange={event => setExchange({ ...exchange, [row.id]: event.target.value })} className="ml-2 rounded-md border border-border bg-surface-main p-2"><option value="">Choose venue</option><option>NSE</option><option>BSE</option></select></label><button disabled={!exchange[row.id]} onClick={async () => { if (!accessToken) return; setError(""); try { await researchRequest(`/portfolio/holdings/${row.id}/identity`, accessToken, "POST", { symbol: row.symbol.replace(/\.(NS|BO)$/, ""), exchange: exchange[row.id] }); onResolved(); } catch (cause) { setError(String(cause)); } }} className="rounded-md border border-border px-3 py-2">Confirm {row.symbol} venue</button></div>)}</section>;
}
