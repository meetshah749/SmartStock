"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ArrowUpRight, RefreshCw } from "lucide-react";

type Assessment = {
  symbol: string; company_name?: string; status: string; stance: string; summary: string;
  supporting_signals: string[]; risks: string[]; what_changes_it: string[];
  features_as_of?: string; source?: string; observations?: number; notice: string;
};
type Shortlist = { items: Assessment[]; analyzed: number; expected: number; scope: string; positive_count: number; notice: string; assessments: Assessment[] };

function useAnalysis<T>(path: string) {
  const [result, setResult] = useState<{path: string; data: T | null; error: boolean}>({path:"",data:null,error:false});
  const [attempt,setAttempt]=useState(0);
  useEffect(()=>{
    const controller=new AbortController();
    fetch(path,{signal:AbortSignal.any([controller.signal,AbortSignal.timeout(45000)])})
      .then(async response=>{if(!response.ok)throw new Error();return response.json();})
      .then(data=>{if(!controller.signal.aborted)setResult({path,data,error:false});})
      .catch(()=>{if(!controller.signal.aborted)setResult({path,data:null,error:true});});
    return ()=>controller.abort();
  },[path,attempt]);
  return {data:result.path===path?result.data:null,error:result.path===path&&result.error,retry:()=>{setResult({path:"",data:null,error:false});setAttempt(x=>x+1);}};
}

const stanceClass = (stance: string) => stance === "Positive setup" ? "text-financial-profit" : stance === "Caution" ? "text-financial-loss" : "text-txt-secondary";
const dateLabel = (stamp: string) => new Date(stamp).toLocaleDateString("en-IN",{timeZone:"Asia/Kolkata",day:"numeric",month:"short",year:"numeric"});

export function ResearchShortlist() {
  const {data,error,retry}=useAnalysis<Shortlist>("/api/v1/market/research-shortlist");
  return <section className="workspace-panel space-y-5 p-5 sm:p-6" aria-labelledby="shortlist-heading">
    <header className="flex flex-wrap items-start justify-between gap-3"><div><p className="eyebrow mb-1">Technical research · no ML forecast</p><h2 id="shortlist-heading" className="section-heading">SmartStock research shortlist</h2><p className="mt-1 text-sm text-txt-secondary">Companies with a positive alignment of trend and momentum rules.</p></div><Link href="/stocks" className="workspace-link">Explore companies<ArrowUpRight className="h-4 w-4" /></Link></header>
    {!data && !error && <p role="status" className="text-sm text-txt-muted">Reviewing completed price history for eight tracked companies…</p>}
    {error && <p role="status" className="text-sm text-txt-muted">Research is temporarily unavailable. <button onClick={retry} className="underline">Try again</button></p>}
    {data && <>
      <p className="text-xs text-txt-muted">{data.analyzed}/{data.expected} companies analyzed · {data.scope}.</p>
      {data.items.length ? <div className="grid gap-5 md:grid-cols-3">{data.items.map(item=><article key={item.symbol} className="min-w-0 border-t border-border pt-4">
        <div className="flex flex-wrap items-center justify-between gap-2"><Link href={`/stocks/${encodeURIComponent(item.symbol)}`} className="workspace-link">{item.symbol}<ArrowUpRight className="h-3.5 w-3.5" /></Link><span className="text-xs font-medium text-financial-profit">{item.stance}</span></div>
        <p className="mt-1 truncate text-xs text-txt-muted">{item.company_name}</p>
        <p className="mt-3 text-sm">{item.supporting_signals[0]}</p>
        <p className="mt-3 text-xs text-txt-secondary"><span className="font-medium">Watch:</span> {item.risks[0] || item.what_changes_it[0]}</p>
        <p className="mt-3 text-xs text-txt-muted">{item.source} · history through {item.features_as_of ? dateLabel(item.features_as_of) : "unavailable"}</p>
      </article>)}</div> : <p className="text-sm text-txt-secondary">{data.analyzed ? "No company in this sample currently meets the positive-setup rules. Mixed or weak evidence is not a buy signal." : "Insufficient current history to assess this sample. No shortlist was fabricated."}</p>}
      <details className="border-t border-border pt-3"><summary className="cursor-pointer text-xs text-txt-muted">All tracked assessments &amp; methodology</summary><ul className="mt-3 grid gap-2 text-sm sm:grid-cols-2">{data.assessments.map(item=><li key={item.symbol}><Link href={`/stocks/${encodeURIComponent(item.symbol)}`} className="text-brand-bright hover:underline">{item.symbol}</Link><span className={`ml-2 ${stanceClass(item.stance)}`}>{item.stance}</span></li>)}</ul><p className="mt-3 text-xs text-txt-muted">{data.notice} Daily-history rules use price versus SMA20/SMA50, Wilder RSI (14), MACD (12/26/9) and five-session momentum. No valuation, fundamentals or news score is included.</p></details>
      <p className="text-xs text-txt-muted">Research leads, not purchase recommendations. Review company fundamentals, risks and your investment goals before acting.</p>
    </>}
  </section>;
}

export function SmartStockAssessment({symbol}:{symbol:string}) {
  const {data,error,retry}=useAnalysis<Assessment>(`/api/v1/stocks/${encodeURIComponent(symbol)}/assessment`);
  return <section className="workspace-panel space-y-4 p-5 sm:p-6" aria-label="SmartStock assessment">
    <header className="flex items-start justify-between gap-4"><div><p className="eyebrow mb-1">Technical analysis</p><h2 className="section-heading">SmartStock assessment</h2></div><button onClick={retry} aria-label="Refresh SmartStock assessment" className="icon-button"><RefreshCw className="h-4 w-4" /></button></header>
    {!data && !error && <p role="status" className="text-sm text-txt-muted">Reviewing trend, momentum and conflicting signals…</p>}
    {error && <p role="status" className="text-sm text-txt-muted">Assessment unavailable. Use refresh to retry.</p>}
    {data && <><div><p className={`text-xl font-semibold ${stanceClass(data.stance)}`}>{data.stance}</p><p className="mt-2 text-sm text-txt-secondary">{data.summary}</p></div>
      <div className="grid gap-5 border-t border-border pt-4 lg:grid-cols-3">{[{title:"Supporting evidence",items:data.supporting_signals},{title:"Risks & conflicting signals",items:data.risks},{title:"What would change the assessment",items:data.what_changes_it}].map(group=><div key={group.title}><h3 className="text-sm font-medium">{group.title}</h3><ul className="mt-2 space-y-2 text-sm text-txt-secondary">{group.items.slice(0,2).map(text=><li key={text}>{text}</li>)}{!group.items.length&&<li>No positive evidence established.</li>}</ul></div>)}</div>
      <details className="border-t border-border pt-3"><summary className="cursor-pointer text-xs text-txt-muted">Source, complete evidence &amp; limitations</summary><p className="mt-3 text-xs text-txt-muted">{data.source || "Source unavailable"}{data.features_as_of ? ` · completed history through ${dateLabel(data.features_as_of)}` : ""}{data.observations ? ` · ${data.observations} daily observations` : ""}. {data.notice}</p>{data.supporting_signals.slice(2).concat(data.risks.slice(2)).map(text=><p key={text} className="mt-2 text-sm text-txt-secondary">{text}</p>)}</details>
    </>}
  </section>;
}
