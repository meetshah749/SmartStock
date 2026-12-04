"use client";
import { FormEvent, useCallback, useEffect, useState } from 'react';
import { ProtectedRoute } from '@/components/auth/ProtectedRoute';
import { useAuth } from '@/lib/auth-context';
import { researchRequest } from '@/lib/research-api';

interface Alert { id: string; symbol: string; exchange: string; metric: string; direction: string; threshold: number; baseline_set: boolean; last_quote_timestamp: string | null; }
interface Notification { id: string; message: string; seen: boolean; created_at: string; email_status: string; }
function Content() {
  const { accessToken } = useAuth();
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [notifications, setNotifications] = useState<Notification[]>([]);
  const [preferences, setPreferences] = useState({ in_app: true, email: false });
  const [error, setError] = useState('');
  const [message, setMessage] = useState('');
  const [busy, setBusy] = useState(false);
  const input = 'mt-1 block w-full rounded-md border border-border bg-surface-main p-2 text-sm';
  const load = useCallback(async () => {
    if (!accessToken) return;
    const [rules, events, prefs] = await Promise.all([
      researchRequest<Alert[]>('/workspace/alerts', accessToken), researchRequest<Notification[]>('/workspace/notifications', accessToken),
      researchRequest<{ in_app: boolean; email: boolean }>('/workspace/preferences', accessToken)]);
    setAlerts(rules); setNotifications(events); setPreferences(prefs);
  }, [accessToken]);
  useEffect(() => { void Promise.resolve().then(load).catch(cause => setError(cause instanceof Error ? cause.message : 'Alerts unavailable')); }, [load]);
  async function action(path: string, method = 'POST', payload?: unknown) {
    if (!accessToken) return;
    setBusy(true); setError(''); setMessage('');
    try { const result = await researchRequest<Record<string, unknown> | undefined>(`/workspace${path}`, accessToken, method, payload); if (path === '/alerts/evaluate' && result) {
        setMessage(`Checked ${result.evaluated} alerts; ${Array.isArray(result.triggered) ? result.triggered.length : 0} new crossings; ${Array.isArray(result.unavailable) ? result.unavailable.length : 0} unavailable quotes.`);
      } else if (path === '/notifications/deliver' && result) {
        const status = String(result.status);
        setMessage(status === 'SMTP_UNAVAILABLE' ? 'Email delivery is unavailable: SMTP is not configured.' : status === 'EMAIL_DISABLED' ? 'Email delivery is disabled in your preferences.' : status === 'VERIFIED_EMAIL_REQUIRED' ? 'Verify your email address before delivery.' : `Delivered ${result.delivered} pending emails.`);
      } else { setMessage(method === 'DELETE' ? 'Removed.' : path === '/alerts' ? 'Alert created. Waiting for the first valid baseline quote.' : 'Saved.'); }
      await load(); }
    catch (cause) { setError(cause instanceof Error ? cause.message : 'Action unavailable'); }
    finally { setBusy(false); }
  }
  function create(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); const form = new FormData(event.currentTarget);
    void action('/alerts', 'POST', { symbol: form.get('symbol'), exchange: form.get('exchange'), metric: form.get('metric'), direction: form.get('direction'), threshold: form.get('threshold') });
  }
  return <div className="space-y-6"><h1 className="text-2xl font-semibold">Alerts & notifications</h1><p className="text-sm text-txt-muted">Metric crossings need a sourced quote no older than 15 minutes. The first observation sets a baseline. Run evaluation here or configure the private alert worker; this page does not promise background monitoring.</p>{error && <p role="alert" className="rounded-md border border-border p-4 text-sm">{error}</p>}{message && <p role="status" className="break-words rounded-md border border-border p-4 text-xs">{message}</p>}
    <form onSubmit={create} className="grid items-end gap-4 rounded-md border border-border bg-surface-card p-5 sm:grid-cols-2 lg:grid-cols-5"><label className="text-xs">Symbol<input name="symbol" required maxLength={80} className={input} /></label><label className="text-xs">Exchange<select name="exchange" className={input}><option>NSE</option><option>BSE</option></select></label><label className="text-xs">Alert metric<select name="metric" className={input}><option value="price">Price (INR)</option><option value="volume">Session volume</option><option value="change_percent">Session change %</option><option value="rsi14">Adjusted daily RSI14</option></select></label><label className="text-xs">Crossing<select name="direction" className={input}><option value="above">At or above</option><option value="below">At or below</option></select></label><label className="text-xs">Threshold (metric units)<input name="threshold" type="number" min="-100" step="0.01" required className={input} /></label><button disabled={busy} className="rounded-md bg-brand-primary px-4 py-2 text-sm text-white">Create alert</button></form>
    <section className="space-y-3 rounded-md border border-border p-5"><h2 className="font-medium">Delivery preferences</h2><label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={preferences.in_app} onChange={event => setPreferences({ ...preferences, in_app: event.target.checked })} />In-app events</label><label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={preferences.email} onChange={event => setPreferences({ ...preferences, email: event.target.checked })} />Email (verified address and configured SMTP required)</label><button disabled={busy} onClick={() => action('/preferences', 'PUT', preferences)} className="rounded-md border border-border px-3 py-2 text-sm">Save preferences</button></section>
    <section className="space-y-3 rounded-md border border-border p-5"><div className="flex flex-wrap items-center justify-between gap-3"><h2 className="font-medium">Alert rules ({alerts.length})</h2><button disabled={busy} onClick={() => action('/alerts/evaluate')} className="rounded-md border border-border px-3 py-2 text-sm">{busy ? 'Processing...' : 'Evaluate now'}</button></div>{!alerts.length && <p className="text-sm text-txt-muted">No alert rules yet.</p>}{alerts.map(alert => <div key={alert.id} className="flex flex-wrap items-center justify-between gap-3 border-t border-border py-3 text-sm"><div>{alert.symbol} · {alert.exchange} · {alert.direction} {alert.metric === "price" ? "INR" : alert.metric} {alert.threshold.toFixed(2)}<p className="mt-1 text-xs text-txt-muted">{alert.baseline_set ? `Last quote: ${alert.last_quote_timestamp}` : 'Waiting for the first valid baseline quote'}</p></div><button disabled={busy} onClick={() => action(`/alerts/${alert.id}`, 'DELETE')} className="rounded-md border border-border px-3 py-2 text-xs">Delete alert</button></div>)}</section>
    <section className="space-y-3 rounded-md border border-border p-5"><div className="flex flex-wrap items-center justify-between gap-3"><h2 className="font-medium">Notifications</h2><button disabled={busy} onClick={() => action('/notifications/deliver')} className="rounded-md border border-border px-3 py-2 text-xs">Process pending email</button></div>{!notifications.length && <p className="text-sm text-txt-muted">No crossing events recorded.</p>}{notifications.map(event => <article key={event.id} className="space-y-2 border-t border-border py-3 text-sm"><p>{event.message}</p><p className="text-xs text-txt-muted">{new Date(event.created_at).toLocaleString()} · Email {event.email_status} · {event.seen ? 'Read' : 'Unread'}</p>{!event.seen && <button disabled={busy} onClick={() => action(`/notifications/${event.id}/seen`, 'PATCH')} className="text-xs text-brand-bright">Mark read</button>}</article>)}</section>
  </div>;
}
export default function Page() { return <ProtectedRoute><Content /></ProtectedRoute>; }
