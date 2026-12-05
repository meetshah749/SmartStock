"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ArrowUpRight, RefreshCw } from "lucide-react";

type Assessment = {
  symbol: string; company_name?: string; status: string; stance: string; summary: string;
  supporting_signals: string[]; risks: string[]; what_changes_it: string[];
  features_as_of?: string; source?: string; observations?: number; notice: string;
  methodology_version?: string; calculated_at?: string; adjustment_status?: string;
  dimensions?: Record<string, {status: string; metrics: Record<string, unknown>; supporting_evidence: string[]; conflicting_evidence: string[]; explanation: string; data_availability: string}>;
  reference?: {close: number; currency?: string; session_date: string};
  current_quote?: {price?: number; timestamp?: string; source?: string; data_status?: string};
  support_resistance?: {support: PriceLevel; resistance: PriceLevel; method: string; lookback_observations: number};
  events?: {type: string; status: string; explanation: string}[];
  monitoring_conditions?: {metric: string; current_value: number; threshold: number; trigger_condition: string; required_confirmation: string; explanation: string}[];
  previous_session?: {timestamp: string; changes: {metric: string; previous: string | number; current: string | number; change?: number}[]};
  data_completeness?: {status: string; reason?: string; calendar_status?: string; freshness?: string; unverified_weekday_gaps?: string[]; excluded_incomplete?: number; warmup?: Record<string, unknown>};
  research_context?: {trader: {explanation: string}; investor: {long_term_trend: string; return60_percent: number | null; explanation: string}};
  limitations?: string[]; score_methodology?: string;
};
type PriceLevel = {status: string; price?: number; distance_price?: number; distance_percent?: number; touches?: number; reason?: string};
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
const metricLabel = (key: string) => key.replaceAll('_', ' ');
const metricValue = (value: unknown): string => value == null ? 'Unavailable' : typeof value === 'number' ? value.toLocaleString('en-IN', {maximumFractionDigits: 4}) : String(value);
function metricRows(metrics: Record<string, unknown>, prefix = ''): [string, string][] {
  return Object.entries(metrics).flatMap(([key, value]) => {
    const label = `${prefix}${metricLabel(key)}`;
    return value !== null && typeof value === 'object'
      ? metricRows(value as Record<string, unknown>, `${label} / `)
      : [[label, metricValue(value)] as [string, string]];
  });
}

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
      <details className="border-t border-border pt-3"><summary className="cursor-pointer text-xs text-txt-muted">All tracked assessments &amp; methodology</summary><ul className="mt-3 grid gap-2 text-sm sm:grid-cols-2">{data.assessments.map(item=><li key={item.symbol}><Link href={`/stocks/${encodeURIComponent(item.symbol)}`} className="text-brand-bright hover:underline">{item.symbol}</Link><span className={`ml-2 ${stanceClass(item.stance)}`}>{item.stance}</span></li>)}</ul><p className="mt-3 text-xs text-txt-muted">{data.notice} Shortlist alignment score: trend +2/-2, momentum +1/-1; mixed, neutral or unavailable dimensions contribute zero. A positive setup requires both dimensions bullish. Volume, volatility, fundamentals and news are not scored.</p></details>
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
    {data && <><div><p className={`text-xl font-semibold ${stanceClass(data.stance)}`}>{data.stance}</p><p className="mt-2 text-sm text-txt-secondary">{data.summary}</p>
      {data.reference && <p className="mt-2 text-xs text-txt-muted">Reference: completed close {metricValue(data.reference.close)} {data.reference.currency || '(currency unverified)'} on {data.reference.session_date}. {data.current_quote?.price != null && <>Separate quote: {metricValue(data.current_quote.price)} · {data.current_quote.timestamp ? new Date(data.current_quote.timestamp).toLocaleString('en-IN', {timeZone: 'Asia/Kolkata'}) + ' IST' : 'timestamp unavailable'} · {data.current_quote.data_status}. </>}Daily indicators use the reference close.</p>}
      {data.dimensions && <dl className="mt-3 flex flex-wrap gap-x-5 gap-y-2 text-sm">{Object.entries(data.dimensions).map(([key, dimension]) => <div key={key}><dt className="inline capitalize text-txt-muted">{metricLabel(key)}: </dt><dd className="inline font-medium">{dimension.status}</dd></div>)}</dl>}
    </div>
      <div className="grid gap-5 border-t border-border pt-4 lg:grid-cols-3">{[{title:"Supporting evidence",items:data.supporting_signals,empty:"No bullish alignment established; review the dimension evidence."},{title:"Risks & conflicting signals",items:data.risks,empty:"No additional conflict established by the available rules."},{title:"What would change the assessment",items:data.what_changes_it,empty:"Insufficient data for measurable monitoring conditions."}].map(group=><div key={group.title}><h3 className="text-sm font-medium">{group.title}</h3><ul className="mt-2 space-y-2 text-sm text-txt-secondary">{group.items.slice(0,2).map(text=><li key={text}>{text}</li>)}{!group.items.length&&<li>{group.empty}</li>}</ul></div>)}</div>
      {data.support_resistance && <div className="border-t border-border pt-3 text-sm"><h3 className="font-medium">Historical support &amp; resistance</h3><dl className="mt-2 grid gap-3 sm:grid-cols-2">{(['support','resistance'] as const).map(kind => {const level=data.support_resistance![kind];return <div key={kind}><dt className="capitalize text-txt-muted">{kind}</dt><dd>{level.status === 'AVAILABLE' ? `${metricValue(level.price)} · ${metricValue(level.distance_percent)}% (${metricValue(level.distance_price)} price units) from close · ${level.touches} confirmed pivots` : `Unavailable: ${level.reason}`}</dd></div>;})}</dl></div>}
      {data.previous_session && <div className="border-t border-border pt-3"><h3 className="text-sm font-medium">Changes since the previous completed session</h3><p className="mt-1 text-xs text-txt-muted">Previous observation: {dateLabel(data.previous_session.timestamp)}</p><ul className="mt-2 space-y-1 text-sm text-txt-secondary">{data.previous_session.changes.filter(change => change.metric !== 'close').sort((a,b) => Number(b.metric === 'trend_status' && b.previous !== b.current) - Number(a.metric === 'trend_status' && a.previous !== a.current)).slice(0,4).map(change => <li key={change.metric}>{metricLabel(change.metric)}: {metricValue(change.previous)} → {metricValue(change.current)}{change.change != null ? ` (${change.change >= 0 ? '+' : ''}${metricValue(change.change)})` : ''}</li>)}</ul></div>}
      <details className="border-t border-border pt-3"><summary className="cursor-pointer text-xs text-txt-muted">Source, complete evidence &amp; limitations</summary><p className="mt-3 text-xs text-txt-muted">{data.source || "Source unavailable"}{data.features_as_of ? ` · completed history through ${dateLabel(data.features_as_of)}` : ""}{data.observations ? ` · ${data.observations} daily observations` : ""}. {data.notice}</p>
        <p className="mt-2 break-words text-xs text-txt-muted">Methodology: {data.methodology_version || 'Unavailable'} · calculated {data.calculated_at ? new Date(data.calculated_at).toLocaleString('en-IN', {timeZone:'Asia/Kolkata'}) + ' IST' : 'unavailable'} · adjustment {data.adjustment_status || 'Unverified'}.</p>
        {data.dimensions && Object.entries(data.dimensions).map(([key, dimension]) => <div key={key} className="mt-4"><h3 className="text-sm font-medium capitalize">{metricLabel(key)} — {dimension.status}</h3><p className="mt-1 text-xs text-txt-muted">{dimension.explanation} Data: {dimension.data_availability}.</p><ul className="mt-2 space-y-1 text-sm text-txt-secondary">{dimension.supporting_evidence.concat(dimension.conflicting_evidence).map(text => <li key={text}>{text}</li>)}</ul><dl className="mt-2 grid gap-x-5 gap-y-2 text-xs sm:grid-cols-2">{metricRows(dimension.metrics).map(([label,value]) => <div key={label} className="min-w-0 break-words"><dt className="text-txt-muted">{label}</dt><dd>{value}</dd></div>)}</dl></div>)}
        {data.monitoring_conditions && <div className="mt-4"><h3 className="text-sm font-medium">Measurable monitoring conditions</h3><ul className="mt-2 space-y-3 text-sm text-txt-secondary">{data.monitoring_conditions.map(condition => <li key={condition.metric}>{condition.explanation}<p className="text-xs text-txt-muted">Current {metricValue(condition.current_value)} · trigger {metricLabel(condition.trigger_condition)} {metricValue(condition.threshold)}. Confirmation: {condition.required_confirmation}.</p></li>)}</ul></div>}
        {data.events && <div className="mt-4"><h3 className="text-sm font-medium">Recent technical events</h3>{data.events.length ? data.events.map((event,index) => <p key={`${event.type}-${index}`} className="mt-2 text-sm text-txt-secondary">{event.explanation} <span className="text-xs text-txt-muted">{metricLabel(event.status)}</span></p>) : <p className="mt-2 text-sm text-txt-muted">No qualifying completed-session event established.</p>}</div>}
        {data.support_resistance && <p className="mt-3 text-xs text-txt-muted">Levels: {data.support_resistance.method}. Lookback: {data.support_resistance.lookback_observations} prior observations.</p>}
        {data.research_context && <div className="mt-4 space-y-2 text-sm text-txt-secondary"><p><span className="font-medium">Trader context: </span>{data.research_context.trader.explanation}</p><p><span className="font-medium">Investor context: </span>{data.research_context.investor.long_term_trend}; 60-session return {metricValue(data.research_context.investor.return60_percent)}{data.research_context.investor.return60_percent != null ? '%' : ''}. {data.research_context.investor.explanation}</p></div>}
        {data.supporting_signals.slice(2).concat(data.risks.slice(2)).map(text=><p key={text} className="mt-2 text-sm text-txt-secondary">{text}</p>)}
        {data.data_completeness && <p className="mt-3 text-xs text-txt-muted">Data completeness: {data.data_completeness.status}. Calendar: {data.data_completeness.calendar_status || 'Unavailable'}. Freshness: {data.data_completeness.freshness || 'Unavailable'}. {data.data_completeness.excluded_incomplete || 0} incomplete observations excluded. {data.data_completeness.unverified_weekday_gaps?.length || 0} unverified weekday gaps. {data.data_completeness.reason}</p>}
        {data.data_completeness?.warmup && <dl className="mt-2 grid gap-2 text-xs sm:grid-cols-2">{metricRows(data.data_completeness.warmup).map(([label,value]) => <div key={label}><dt className="text-txt-muted">{label}</dt><dd>{value}</dd></div>)}</dl>}
        {data.limitations?.map(text => <p key={text} className="mt-2 text-xs text-txt-muted">{text}</p>)}<p className="mt-2 text-xs text-txt-muted">{data.score_methodology}</p>
      </details>
    </>}
  </section>;
}
