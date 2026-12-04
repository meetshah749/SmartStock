"use client";

import { useCallback, useEffect, useSyncExternalStore } from "react";
import { cleanRecord, MarketPage, MarketRecord, readPage, SavedPage, validPage, writePages } from "./market-cache";

type State = { pages: SavedPage[]; loading: boolean; error: string; pending: boolean };
type Entry = { state: State; listeners: Set<() => void>; flight?: Promise<void>; prefetched?: SavedPage; touched: number; scroll: number };
const entries = new Map<string, Entry>();
const EMPTY: State = { pages: [], loading: true, error: "", pending: false };
const dirty = new Map<string, SavedPage>();
let persistenceTimer: ReturnType<typeof setTimeout> | undefined;
function persist(page: SavedPage) {
  dirty.set(page.key, page);
  if (!persistenceTimer) persistenceTimer = setTimeout(() => {
    const batch = [...dirty.values()]; dirty.clear(); persistenceTimer = undefined;
    void writePages(batch);
  }, 750);
}
function entryFor(key: string) {
  let entry = entries.get(key);
  if (!entry) {
    entry = { state: EMPTY, listeners: new Set(), touched: Date.now(), scroll: 0 };
    entries.set(key, entry);
    for (const [oldKey, old] of entries) if (entries.size > 20 && !old.listeners.size) entries.delete(oldKey);
  }
  return entry;
}
function publish(entry: Entry, patch: Partial<State>) {
  entry.state = { ...entry.state, ...patch };
  entry.listeners.forEach(listener => listener());
}
async function load(key: string, next = false, force = false, prefetch = false): Promise<void> {
  const entry = entryFor(key);
  const requestedCursor = entry.state.pages.at(-1)?.next_cursor;
  if (entry.flight) return next && !prefetch ? entry.flight.then(() => {
    if (entry.state.pages.at(-1)?.next_cursor === requestedCursor) return load(key, true);
  }) : entry.flight;
  entry.flight = (async () => {
    const pages = entry.state.pages;
    const cursor = next ? pages.at(-1)?.next_cursor : null;
    if (next && !cursor) return;
    const cacheKey = key + "&cursor=" + (cursor || "");
    if (next && entry.prefetched?.key === cacheKey) {
      if (!prefetch) {
        publish(entry, { pages: [...pages, entry.prefetched] });
        entry.prefetched = undefined;
      }
      return;
    }
    if (next) {
      const cached = await readPage(cacheKey);
      if (cached && cached.directory_version === pages[0]?.directory_version && Date.now() - cached.savedAt < 60000) {
        if (prefetch) entry.prefetched = cached;
        else publish(entry, { pages: [...entry.state.pages, cached] });
        return;
      }
    }
    if (!next && !pages.length) {
      const cached = await readPage(cacheKey);
      if (cached) publish(entry, { pages: [cached], loading: false });
    }
    let current = entry.state.pages;
    if (!next && !force && current.length && Date.now() - current[0].savedAt < 60000) return;
    publish(entry, { pending: true });
    try {
      const response = await fetch(`/api/v1/market/catalog?${key}${cursor ? "&cursor=" + encodeURIComponent(cursor) : ""}`, { signal: AbortSignal.timeout(15000) });
      if (!response.ok) throw new Error(response.status === 409 ? "Directory changed. Refresh the list to continue." : "Directory temporarily unavailable.");
      const data: unknown = await response.json();
      if (!validPage(data)) throw new Error("The directory response was invalid.");
      current = entry.state.pages; // Preserve ticks that arrived during pagination/revalidation.
      const page: SavedPage = { ...(data as MarketPage), key: cacheKey, savedAt: Date.now() };
      const previous = new Map(current.flatMap(p => p.records).map(row => [row.instrument_id, row]));
      page.records = page.records.map(row => cleanRecord({ ...previous.get(row.instrument_id), ...row }));
      const changed = current[0] && current[0].directory_version !== page.directory_version;
      if (next && prefetch) { entry.prefetched = page; persist(page); return; }
      publish(entry, { pages: next ? [...current, page] : changed ? [page] : [page, ...current.slice(1)], error: "", loading: false });
      persist(page);
    } catch (cause) {
      publish(entry, { error: cause instanceof Error ? cause.message : "Directory unavailable.", loading: false });
    } finally { publish(entry, { pending: false }); }
  })().finally(() => { entry.flight = undefined; });
  return entry.flight;
}

export function useMarketDirectory(key: string) {
  const subscribe = useCallback((listener: () => void) => {
    const entry = entryFor(key); entry.listeners.add(listener);
    return () => { entry.listeners.delete(listener); };
  }, [key]);
  const state = useSyncExternalStore(subscribe, () => entryFor(key).state, () => EMPTY);
  useEffect(() => { void load(key); }, [key]);
  return { ...state, loadNext: useCallback(() => load(key, true), [key]),
    prefetchNext: useCallback(() => load(key, true, false, true), [key]),
    retry: useCallback(() => load(key, false, true), [key]) };
}
export function saveMarketScroll(key: string, y: number) { entryFor(key).scroll = y; }
export function marketScroll(key: string) { return entryFor(key).scroll; }

interface SyncPayload {
  version: string; sequence: number; from_sequence?: number; reset: boolean;
  records: MarketRecord[];
  updates: { sequence: number; symbol: string; fields: Partial<MarketRecord> }[];
  market_status: string; provider_status: string; provider_unavailable: boolean;
}
type Health = { status: string; updatedAt: string | null; checkedAt?: number };
const healthListeners = new Set<() => void>();
let health: Health = { status: "Connecting", updatedAt: null };
const SERVER_HEALTH: Health = { status: "Connecting", updatedAt: null };
function setHealth(status: string, updatedAt = health.updatedAt) {
  health = { status, updatedAt, checkedAt: Date.now() }; healthListeners.forEach(listener => listener());
}
function apply(payload: SyncPayload) {
  const changes = new Map<string, Partial<MarketRecord>>();
  for (const record of payload.records) changes.set(record.symbol, record);
  for (const update of payload.updates) changes.set(update.symbol, { ...changes.get(update.symbol), ...update.fields });
  for (const entry of entries.values()) {
    let modified = false;
    const pages = entry.state.pages.map(page => {
      let changed = false;
      const records = page.records.map(row => {
        const fields = changes.get(row.symbol);
        if (!fields || (fields.timestamp && row.timestamp && fields.timestamp < row.timestamp)) return row;
        changed = modified = true;
        return cleanRecord({ ...row, ...fields });
      });
      if (!changed) return page;
      const updated = { ...page, records, syncVersion: payload.version, syncSequence: payload.sequence }; persist(updated); return updated;
    });
    if (modified) publish(entry, { pages });
  }
  const stamps = [...changes.values()].map(row => row.timestamp).filter((stamp): stamp is string => !!stamp && Number.isFinite(Date.parse(stamp)));
  const newest = stamps.sort().at(-1) || health.updatedAt;
  const fresh = newest && Date.now() - Date.parse(newest) < 60000;
  setHealth(payload.provider_unavailable ? "Stale · provider unavailable" : /closed|CLOSED/.test(payload.market_status) ? "Market closed" : payload.provider_status === "LIVE" && fresh ? "Live" : "Snapshot · awaiting fresh data", newest);
}

// One runtime per tab; Web Locks elect one connection for identical subscriptions
// across tabs, with BroadcastChannel forwarding checkpoints and partial changes.
let active: { key: string; count: number; stop: () => void } | undefined;
function startSync(symbols: string[]) {
  const key = [...symbols].sort().join(",");
  if (!key) return () => {};
  if (active?.key === key) { active.count++; return () => { if (active && --active.count === 0) { active.stop(); active = undefined; } }; }
  active?.stop();
  let stopped = false, running = false, version = "", sequence = 0, failures = 0;
  let controller: AbortController | undefined;
  let timer: ReturnType<typeof setTimeout>;
  let lastContact = 0;
  const channel = typeof BroadcastChannel !== "undefined" ? new BroadcastChannel("smartstock-market:" + key) : null;
  const accept = (payload: SyncPayload, broadcast = true) => {
    if (typeof payload.version !== "string" || !Number.isSafeInteger(payload.sequence) || !Array.isArray(payload.records) || !Array.isArray(payload.updates)) throw new Error("Invalid sync frame");
    if (payload.version === version && payload.sequence < sequence) return;
    if (!payload.reset && (payload.version !== version || (payload.from_sequence !== undefined && payload.from_sequence > sequence))) throw new Error("Missing sync checkpoint");
    // A frame is a cumulative checkpoint from the requested sequence; unrelated
    // instrument sequences may be skipped. No per-stock sequence assumptions.
    const previous = sequence;
    version = payload.version; sequence = payload.sequence; failures = 0; lastContact = Date.now();
    apply({ ...payload, updates: payload.updates.filter(update => update.sequence > previous) }); if (broadcast) channel?.postMessage(payload);
  };
  let lastPayload: SyncPayload | undefined;
  if (channel) channel.onmessage = event => {
    if (event.data?.type === "hello") {
      if (running && lastPayload) {
        const records = [...new Map([...entries.values()].flatMap(entry => entry.state.pages.flatMap(page => page.records)).filter(row => symbols.includes(row.symbol)).map(row => [row.symbol, row])).values()];
        channel.postMessage({ ...lastPayload, reset: true, records, updates: [] });
      }
      return;
    }
    try { accept(event.data, false); } catch {
      // A follower that missed BroadcastChannel frames asks the leader for a
      // controlled current snapshot; it never silently advances over a gap.
      version = ""; sequence = 0; channel.postMessage({ type: "hello" });
    }
  };
  const params = () => new URLSearchParams({ symbols: key, version, since: String(sequence) });
  const run = async () => {
    if (stopped) return;
    if (!navigator.onLine || document.hidden) {
      setHealth(!navigator.onLine ? "Offline · cached data" : "Paused · cached data");
      timer = setTimeout(() => void attempt(), 10000); return;
    }
    controller = new AbortController();
    try {
      // A dead connection must expire even if the browser never raises onerror.
      const response = await fetch(`/api/v1/market/events?${params()}`, { signal: AbortSignal.any([controller.signal, AbortSignal.timeout(70000)]) });
      if (response.status === 401 || response.status === 403) {
        // Read-only snapshots are available on a private localhost development
        // instance; owner authentication still controls the streaming feed.
        const preview = await fetch(`/api/v1/market/snapshots?${new URLSearchParams({ symbols: symbols.slice(0, 20).join(",") })}`, { signal: AbortSignal.any([controller.signal, AbortSignal.timeout(25000)]) });
        if (preview.ok) {
          const payload = await preview.json();
          accept(payload);
          setHealth(payload.provider_unavailable ? "Snapshot unavailable · cached data" : "Snapshot · private preview");
        } else setHealth("Quotes restricted · sign in as configured feed owner");
        timer = setTimeout(() => void attempt(), 60000); return;
      }
      if (!response.ok || !response.body || !response.headers.get("content-type")?.includes("text/event-stream")) throw new Error("Stream unavailable");
      const reader = response.body.getReader(); const decoder = new TextDecoder();
      let buffer = "";
      // Reset the watchdog for every checkpoint. It also catches a stalled proxy.
      let watchdog: ReturnType<typeof setTimeout>;
      const arm = () => { clearTimeout(watchdog); watchdog = setTimeout(() => controller?.abort(), 40000); };
      arm();
      try {
        while (!stopped) {
          const { value, done } = await reader.read(); if (done) break;
          buffer += decoder.decode(value, { stream: true });
          if (buffer.length > 2 * 1024 * 1024) throw new Error("Oversized sync frame");
          let end;
          while ((end = buffer.indexOf("\n\n")) >= 0) {
            const frame = buffer.slice(0, end); buffer = buffer.slice(end + 2);
            if (frame.startsWith("data: ")) { lastPayload = JSON.parse(frame.slice(6)); accept(lastPayload!); arm(); }
          }
        }
      } finally { clearTimeout(watchdog!); await reader.cancel().catch(() => {}); }
      timer = setTimeout(() => void attempt(), 500 + Math.random() * 500);
    } catch {
      if (stopped) return;
      if (!navigator.onLine || document.hidden) {
        setHealth(!navigator.onLine ? "Offline · cached data" : "Paused · cached data");
        timer = setTimeout(() => void attempt(), 10000); return;
      }
      setHealth(navigator.onLine ? "Reconnecting · cached data" : "Offline · cached data");
      failures++;
      // Bounded incremental polling fallback; never redownload the directory.
      try {
        controller = new AbortController();
        const response = await fetch(`/api/v1/market/changes?${params()}`, { signal: AbortSignal.any([controller!.signal, AbortSignal.timeout(12000)]) });
        if (response.ok) { const attempts = failures; accept(await response.json()); failures = attempts; }
      } catch { /* Preserve all cached records during outages. */ }
      timer = setTimeout(() => void attempt(), Math.max(15000, Math.min(30000, 2000 * 2 ** Math.min(failures, 4))) * (0.8 + Math.random() * 0.4));
    }
  };
  const attempt = async () => {
    if (stopped || running) return;
    clearTimeout(timer);
    running = true;
    try {
    if (navigator.locks && channel) {
      try {
        await navigator.locks.request("smartstock-market:" + key, { ifAvailable: true }, async lock => {
          if (lock) await run();
          else {
            channel.postMessage({ type: "hello" });
            if (Date.now() - lastContact > 45000) setHealth("Waiting for shared connection · cached data");
            timer = setTimeout(() => void attempt(), 10000);
          }
        });
      } catch { if (!stopped) await run(); }
    } else await run();
    } finally { running = false; }
  };
  const recover = () => { controller?.abort(); clearTimeout(timer); timer = setTimeout(() => void attempt(), 100); };
  window.addEventListener("online", recover); window.addEventListener("offline", recover);
  document.addEventListener("visibilitychange", recover);
  void attempt();
  const runtime = { key, count: 1, stop: () => {
    stopped = true; controller?.abort(); clearTimeout(timer); channel?.close();
    window.removeEventListener("online", recover); window.removeEventListener("offline", recover);
    document.removeEventListener("visibilitychange", recover);
  } };
  active = runtime;
  return () => { if (active === runtime && --runtime.count === 0) { runtime.stop(); active = undefined; } };
}

export function useMarketSync(symbols: string[]) {
  const key = [...symbols].sort().join(",");
  useEffect(() => startSync(key ? key.split(",") : []), [key]);
  return useSyncExternalStore(listener => { healthListeners.add(listener); return () => { healthListeners.delete(listener); }; }, () => health, () => SERVER_HEALTH);
}
