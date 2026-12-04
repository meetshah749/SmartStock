"use client";
import Link from 'next/link';
import { FormEvent, ReactNode, useEffect, useState } from 'react';
import { useAuth } from '@/lib/auth-context';
import { researchRequest } from '@/lib/research-api';

interface Statement { id: string; kind: string; period_end: string; published_at: string; provider: string; source_url: string; currency: string; is_fixture: boolean; amounts: Record<string, string | null>; metrics: Record<string, string | null>; }
interface Article { id: string; title: string; excerpt: string; source: string; url: string; published_at: string; data_status: string; sentiment: { label: string; status: string } | null; }
interface Prediction { status: string; notice?: string; label?: string; probabilities?: Record<string, number>; model_created_at?: string; held_out_metrics?: Record<string, number>; explanation?: { status: string; notice: string; class?: string; contributions?: { feature: string; value: number }[] }; }
interface Intelligence { score: number | null; status: string; coverage: number; methodology: string; }

export type ResearchPanels = Record<'statements' | 'fundamentals' | 'news' | 'ai', ReactNode>;
export function ResearchWorkspace({ symbol, exchange, renderSections }: {
  symbol: string; exchange: string; renderSections?: (panels: ResearchPanels) => ReactNode;
}) {
  const { accessToken } = useAuth();
  const venue = exchange === 'BSE' ? 'BSE' : 'NSE';
  const [statements, setStatements] = useState<Statement[]>([]);
  const [articles, setArticles] = useState<Article[]>([]);
  const [shareholding, setShareholding] = useState<{ id: string; data: { period_end: string; published_at: string; categories: Record<string, string>; source_url: string; is_fixture: boolean } }[]>([]);
  const [newsSort, setNewsSort] = useState('newest');
  const [prediction, setPrediction] = useState<Prediction | null>(null);
  const [score, setScore] = useState<Intelligence | null>(null);
  const [peers, setPeers] = useState<string[]>([]);
  const [loading, setLoading] = useState(false);
  const [errors, setErrors] = useState<string[]>([]);
  const [attempt, setAttempt] = useState(0);
  const [horizon, setHorizon] = useState('5');
  const [scope, setScope] = useState('consolidated');
  const [fixtures, setFixtures] = useState(false);
  const [kind, setKind] = useState('statement');
  const [message, setMessage] = useState('');
  const [busy, setBusy] = useState(false);
  const [syncMessage, setSyncMessage] = useState('');
  async function syncNews() {
    setBusy(true); setSyncMessage('');
    try {
      const result = await researchRequest<{ status: string; imported: number; rejected: number }>(`/research/${encodeURIComponent(symbol)}/sync-news?exchange=${venue}`, accessToken!, 'POST');
      setSyncMessage(`Marketaux: ${result.status}. Imported ${result.imported}; rejected ${result.rejected}.`);
      setAttempt(value => value + 1);
    } catch (error) { setSyncMessage(error instanceof Error ? error.message : 'News synchronization unavailable.'); }
    finally { setBusy(false); }
  }


  useEffect(() => { if (accessToken) void researchRequest<{ statement_scope: string; default_horizon: number; news_sort: string }>('/documents/preferences', accessToken).then(prefs => { setScope(prefs.statement_scope); setHorizon(String(prefs.default_horizon)); setNewsSort(prefs.news_sort); }).catch(() => {}); }, [accessToken]);
  useEffect(() => {
  if (!accessToken) return;
    const controller = new AbortController();
    queueMicrotask(() => { if (!controller.signal.aborted) { setLoading(true); setErrors([]); } });
    const prefix = `/research/${encodeURIComponent(symbol)}`;
    const request = <T,>(path: string) => researchRequest<T>(path, accessToken, 'GET', undefined, AbortSignal.any([controller.signal, AbortSignal.timeout(60000)]));
    Promise.allSettled([
      request<{ statements: Statement[] }>(`${prefix}/statements?exchange=${venue}&scope=${scope}&include_fixtures=${fixtures}`),
      request<{ articles: Article[] }>(`${prefix}/news?exchange=${venue}&include_fixtures=${fixtures}`),
      request<Prediction>(`${prefix}/prediction?horizon=${horizon}`), request<Intelligence>(`${prefix}/intelligence?exchange=${venue}`),
      request<{ symbols: string[] }>(`${prefix}/peers`),
      request<{ snapshots: typeof shareholding }>(`${prefix}/shareholding?exchange=${venue}&include_fixtures=${fixtures}`),
    ]).then(([financials, news, model, intelligence, peerResult, ownership]) => {
      if (controller.signal.aborted) return;
      setStatements(financials.status === 'fulfilled' ? financials.value.statements : []);
      setArticles(news.status === 'fulfilled' ? news.value.articles : []);
      setPrediction(model.status === 'fulfilled' ? model.value : null);
      setScore(intelligence.status === 'fulfilled' ? intelligence.value : null);
      setPeers(peerResult.status === 'fulfilled' ? peerResult.value.symbols : []);
      setShareholding(ownership.status === 'fulfilled' ? ownership.value.snapshots : []);
      setErrors([financials, news, model, intelligence, peerResult, ownership].flatMap((result, index) => result.status === 'rejected' ? [`${['Statements', 'News', 'Prediction', 'Score', 'Peers', 'Shareholding'][index]}: ${result.reason instanceof Error ? result.reason.message : 'Unavailable'}`] : []));
    }).finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => controller.abort();
  }, [accessToken, symbol, venue, horizon, scope, fixtures, attempt]);
  async function importSource(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); if (!accessToken) return;
    setBusy(true); setMessage('');
    const form = new FormData(event.currentTarget);
    try {
      const input = JSON.parse(String(form.get('payload')));
      if (!input || typeof input !== 'object' || Array.isArray(input)) throw new Error('Enter one source record.');
      const payload = { ...input, ...(kind === 'article' ? { instruments: [{ symbol, exchange: venue }] } : { symbol, exchange: venue }), rights_confirmed: form.get('rights') === 'on' };
      const result = await researchRequest<{ duplicate: boolean }>(kind === 'shareholding' ? '/documents/shareholding' : `/research/${kind === 'statement' ? 'statements' : 'articles'}`, accessToken, 'POST', payload);
      setMessage(result.duplicate ? 'Source already imported.' : 'Source imported. Fixtures require Include fixtures to be visible.'); setAttempt(value => value + 1);
    } catch (cause) { setMessage(cause instanceof Error ? cause.message : 'Import failed.'); }
    finally { setBusy(false); }
  }
  if (!accessToken) {
    const notice = <section className="rounded-md border border-border p-5 text-sm"><h2 className="font-semibold">Sourced research workspace</h2><p className="mt-2 text-txt-muted">Sign in to view your imported statements, news and evaluated-model availability.</p><Link href="/login" className="mt-3 inline-block text-brand-bright">Sign in</Link></section>;
    return renderSections ? renderSections({ statements: notice, fundamentals: notice, news: notice, ai: notice }) : notice;
  }
  const input = 'mt-1 block w-full rounded-md border border-border bg-surface-main p-2 text-sm';
  const panels: ResearchPanels = {
    statements: <section className="workspace-panel space-y-5 p-5 sm:p-6">
    <div className="flex flex-wrap items-center justify-between gap-3"><h2 className="text-lg font-semibold">Sourced research</h2><button onClick={() => setAttempt(value => value + 1)} className="rounded-md border border-border px-3 py-2 text-xs">Refresh research</button></div>
    <p className="text-xs text-txt-muted">Your source imports retain publication dates and ownership. This does not imply a live statements/news feed or an activated model.</p>
    {loading && <p role="status" className="text-sm text-txt-muted">Loading sourced research...</p>}{errors.map(error => <p role="alert" key={error} className="text-xs text-txt-muted">{error}</p>)}
<div className="flex flex-wrap gap-4"><label className="text-xs">Statement scope<select value={scope} onChange={event => setScope(event.target.value)} className={input}><option value="consolidated">Consolidated</option><option value="standalone">Standalone</option></select></label><label className="flex items-center gap-2 text-xs"><input type="checkbox" checked={fixtures} onChange={event => setFixtures(event.target.checked)} />Include labelled fixtures</label></div>
<div><h3 className="font-medium">Financial statements</h3>{!loading && !statements.length && <p className="mt-2 text-sm text-txt-muted">No authorized statements available for this instrument and scope.</p>}{statements.map(row => <details key={row.id} className="mt-3 rounded-md border border-border p-3 text-sm"><summary className="cursor-pointer">{row.kind} · Ended {row.period_end} · {row.is_fixture ? 'FIXTURE' : 'USER IMPORT'}</summary><p className="mt-2 text-xs text-txt-muted">{row.provider} · Published {new Date(row.published_at).toLocaleString()} · {row.currency}, base units</p><dl className="mt-3 grid gap-3 sm:grid-cols-2">{Object.entries({ ...row.amounts, ...row.metrics }).map(([key, value]) => <div key={key}><dt className="text-xs text-txt-muted">{key.replaceAll('_', ' ')}</dt><dd className="break-all font-numeric">{value ?? 'Unavailable'}</dd></div>)}</dl><a href={row.source_url} target="_blank" rel="noreferrer" className="mt-3 inline-block text-xs text-brand-bright">View supplied source</a></details>)}</div>
<details className="border-t border-border pt-4"><summary className="cursor-pointer text-sm font-medium">Import an authorized source record</summary><p className="mt-2 text-xs text-txt-muted">Advanced private import. Statements require kind, period_type, period_start/end, published_at with timezone, currency, scale, scope, provider, source_url, version and a values object. News requires title, excerpt, source, url and published_at. Shareholding requires period_end, published_at, source_url, provider, version and a disjoint categories percentage object. Set is_fixture true for test data.</p><form onSubmit={importSource} className="mt-3 space-y-3"><label className="block text-xs">Record type<select value={kind} onChange={event => setKind(event.target.value)} className={input}><option value="statement">Statement</option><option value="article">News article</option><option value="shareholding">Shareholding disclosure</option></select></label><label className="block text-xs">Source record JSON<textarea name="payload" required rows={8} maxLength={30000} className={`${input} font-mono`} /></label><label className="flex items-start gap-2 text-xs"><input type="checkbox" name="rights" required />I am authorized to import and process this source for private research.</label><button disabled={busy} className="rounded-md bg-brand-primary px-4 py-2 text-sm text-white disabled:opacity-50">{busy ? 'Importing...' : 'Import source'}</button>{message && <p role="status" className="text-xs text-txt-muted">{message}</p>}</form></details>
    </section>,
    fundamentals: <section className="workspace-panel space-y-5 p-5 sm:p-6">
<div className="border-t border-border pt-4"><h3 className="font-medium">Transparent intelligence score</h3><p className="mt-2 text-lg font-numeric">{score?.score == null ? 'Unavailable' : `${score.score.toFixed(1)} / 100`}</p><p className="mt-2 text-xs text-txt-muted">{score?.methodology || 'Technical and recent source-backed sentiment inputs are unavailable.'}</p>{score && <p className="mt-2 text-xs text-txt-muted">Coverage {(score.coverage*100).toFixed(0)}% · {score.status}</p>}</div>
<div className="border-t border-border pt-4"><h3 className="font-medium">Shareholding disclosures</h3>{!loading && !shareholding.length && <p className="mt-2 text-sm text-txt-muted">No authorized shareholding disclosures available.</p>}{shareholding.map(row => <article key={row.id} className="mt-3 rounded-md border border-border p-3 text-sm"><p>Ended {row.data.period_end} · {row.data.is_fixture ? 'FIXTURE' : 'USER IMPORT'}</p><dl className="mt-2 grid gap-2 sm:grid-cols-2">{Object.entries(row.data.categories).map(([category, value]) => <div key={category}><dt className="text-xs text-txt-muted">{category}</dt><dd>{value}%</dd></div>)}</dl><a href={row.data.source_url} target="_blank" rel="noreferrer" className="mt-2 inline-block text-xs text-brand-bright">View supplied disclosure</a></article>)}</div>
<div className="border-t border-border pt-4"><h3 className="font-medium">Curated sector peers</h3><div className="mt-2 flex flex-wrap gap-3">{peers.map(peer => <Link key={peer} href={`/stocks/${encodeURIComponent(peer)}`} className="text-sm text-brand-bright">{peer}</Link>)}{!peers.length && <p className="text-xs text-txt-muted">Peer metadata unavailable.</p>}</div></div>
    </section>,
    news: <section className="workspace-panel space-y-5 p-5 sm:p-6">
<div className="border-t border-border pt-4"><h3 className="font-medium">Your sourced news</h3><button disabled={busy} onClick={syncNews} className="mt-3 rounded-md border border-border px-3 py-2 text-xs disabled:opacity-50">Sync Marketaux news</button><p className="mt-2 text-xs text-txt-muted">Private headlines/excerpts, exact venue mapping, up to three per request. Cached for one hour. Sentiment is a local model interpretation.</p>{syncMessage && <p role="status" className="mt-2 text-xs">{syncMessage}</p>}{!loading && !articles.length && <p className="mt-2 text-sm text-txt-muted">No authorized articles imported or synchronized.</p>}{[...articles].sort((a, b) => newsSort === 'oldest' ? a.published_at.localeCompare(b.published_at) : b.published_at.localeCompare(a.published_at)).map(row => <article key={row.id} className="mt-3 rounded-md border border-border p-3"><a href={row.url} target="_blank" rel="noreferrer" className="text-sm font-medium hover:underline">{row.title}</a><p className="mt-2 text-xs text-txt-muted">{row.excerpt}</p><p className="mt-2 text-xs text-txt-muted">{row.source} · {new Date(row.published_at).toLocaleString()} · {row.data_status}</p><p className="mt-2 text-xs">Sentiment: {row.sentiment ? `${row.sentiment.label} · ${row.sentiment.status}` : 'Unavailable: no eligible local model'}</p></article>)}</div>
    </section>,
    ai: <section className="workspace-panel space-y-5 p-5 sm:p-6">
      <h2 className="section-heading">AI insights</h2>
      <p className="text-sm text-txt-secondary">Evaluated model availability, forecast horizon and uncertainty. Predictions require an eligible trained model; unavailable outputs remain unavailable.</p>
<div className="border-t border-border pt-4"><label className="text-xs">Prediction horizon<select value={horizon} onChange={event => setHorizon(event.target.value)} className={input}>{['1', '5', '20'].map(value => <option value={value} key={value}>{value} trading sessions</option>)}</select></label><h3 className="mt-3 font-medium">Evaluated model</h3><p className="mt-2 text-sm text-txt-muted">{prediction?.label ? `${prediction.label} · ${prediction.status}` : prediction?.notice || 'No eligible evaluated prediction available.'}</p>{prediction?.probabilities && <dl className="mt-3 flex flex-wrap gap-5">{Object.entries(prediction.probabilities).map(([label, value]) => <div key={label}><dt className="text-xs text-txt-muted">{label}</dt><dd>{(value*100).toFixed(1)}%</dd></div>)}</dl>}{prediction?.held_out_metrics && <p className="mt-2 text-xs text-txt-muted">Held-out balanced accuracy {prediction.held_out_metrics.balanced_accuracy?.toFixed(3)} · Macro F1 {prediction.held_out_metrics.macro_f1?.toFixed(3)} · Model {prediction.model_created_at}</p>}{prediction?.explanation && <div className="mt-2 text-xs text-txt-muted"><p>SHAP {prediction.explanation.status}: {prediction.explanation.notice}</p>{prediction.explanation.contributions && <dl className="mt-3 grid gap-2 sm:grid-cols-2">{prediction.explanation.contributions.map(item => <div key={item.feature}><dt>{item.feature} ? {prediction.explanation?.class}</dt><dd className="font-numeric">{item.value.toFixed(4)}</dd></div>)}</dl>}</div>}</div>
    </section>,
  };
  return renderSections ? renderSections(panels) : <div className="space-y-6">{Object.values(panels)}</div>;
}
