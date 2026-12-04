import { expect, test } from "@playwright/test";

const cards = (page: import("@playwright/test").Page) => page.locator("[data-market-symbol]");

test("cached navigation restores scroll and corrupt records recover from the network", async ({ page }) => {
  await page.goto("/stocks");
  await expect(cards(page).first()).toBeVisible();
  await page.getByRole("button", { name: "Load more companies", exact: true }).scrollIntoViewIfNeeded();
  await expect.poll(() => cards(page).count()).toBeGreaterThanOrEqual(20);
  await page.evaluate(() => window.scrollTo(0, 650));
  await expect.poll(() => page.evaluate(() => window.scrollY)).toBeGreaterThan(500);
  await page.getByRole("link", { name: "Compare stocks", exact: true }).click();
  await page.getByRole("link", { name: "Markets", exact: true }).click();
  await expect(cards(page).first()).toBeAttached();
  await expect.poll(() => page.evaluate(() => window.scrollY)).toBeGreaterThan(500);
  await expect.poll(() => page.evaluate(async () => new Promise<number>(resolve => {
    const request = indexedDB.open("smartstock-market", 2);
    request.onsuccess = () => { const db = request.result; const count = db.transaction("pages").objectStore("pages").count(); count.onsuccess = () => { resolve(count.result); db.close(); }; };
  }))).toBeGreaterThan(0);
  const id = await cards(page).first().getAttribute("data-market-symbol");
  await page.evaluate(async symbol => new Promise<void>(resolve => {
    const request = indexedDB.open("smartstock-market", 2);
    request.onsuccess = () => {
      const db = request.result; const tx = db.transaction("records", "readwrite");
      tx.objectStore("records").put({ instrument_id: `NSE:${symbol}`, symbol, company_name: null, sector: [], exchange: "NSE" });
      tx.oncomplete = () => { db.close(); resolve(); };
    };
  }), id);
  await page.reload();
  await expect(cards(page).first()).toBeVisible();
  await expect(page.getByText("Stock directory unavailable", { exact: true })).toHaveCount(0);
});

test("directory is progressive, globally searchable and sortable, and persistent during outages", async ({ page, context }, testInfo) => {
  const calls: string[] = [];
  page.on("request", request => { if (request.url().includes("/market/catalog")) calls.push(request.url()); });
  await page.goto("/stocks");
  await expect(cards(page).first()).toBeVisible();
  expect(await cards(page).count()).toBeLessThanOrEqual(20);
  await page.getByRole("button", { name: "Load more companies", exact: true }).scrollIntoViewIfNeeded();
  await expect.poll(() => cards(page).count()).toBeGreaterThanOrEqual(20);
  expect(new Set(calls).size).toBe(calls.length);
  await page.getByLabel("Filter directory", { exact: true }).fill("TATASTEEL");
  await expect(cards(page)).toHaveCount(1);
  await expect(cards(page).first()).toContainText("TATASTEEL");
  await page.getByLabel("Filter directory", { exact: true }).fill("");
  await page.getByLabel("Sort directory", { exact: true }).selectOption("company_name");
  await expect(cards(page).first()).toContainText("ABB India Limited");
  await page.getByRole("button", { name: "BSE", exact: true }).click();
  await expect(page.getByRole("button", { name: "BSE", exact: true })).toHaveAttribute("aria-pressed", "true");
  // Return to the default query, allowing the batched IndexedDB transaction to commit.
  await page.getByRole("button", { name: "All Markets", exact: true }).click();
  await page.getByLabel("Sort directory", { exact: true }).selectOption("symbol");
  await expect(cards(page).first()).toBeVisible();
  await expect.poll(() => page.evaluate(async () => {
    return new Promise<number>(resolve => { const request = indexedDB.open("smartstock-market", 2); request.onsuccess = () => { const db = request.result; const count = db.transaction("pages").objectStore("pages").count(); count.onsuccess = () => { resolve(count.result); db.close(); }; }; });
  })).toBeGreaterThan(0);
  await page.route("**/api/v1/market/**", route => route.fulfill({ status: 503, json: { detail: "Test outage" } }));
  await page.reload();
  await expect(cards(page).first()).toBeVisible();
  await context.setOffline(true);
  await expect(page.getByRole("status").filter({ hasText: "Offline" })).toBeVisible();
  await expect(cards(page).first()).toBeVisible();
  await context.setOffline(false);
  await page.unroute("**/api/v1/market/**");
  await expect(cards(page).first()).toBeVisible();
  await testInfo.attach("directory-requests", { body: JSON.stringify(calls, null, 2), contentType: "application/json" });
});

test("partial updates, duplicate frames, no-change heartbeats, reconnect, and closed status", async ({ page }, testInfo) => {
  let connections = 0;
  let subscription = "";
  const stamp = new Date().toISOString();
  await page.route("**/api/v1/market/events?**", async route => {
    connections++;
    const symbols = new URL(route.request().url()).searchParams.get("symbols")!.split(",");
    subscription = symbols.join(",");
    const record = { instrument_id: `NSE:${symbols[0]}`, symbol: symbols[0], price: 123.45, currency: "INR", timestamp: stamp, data_status: "LIVE" };
    const base = { version: "mock-feed", sequence: 1, reset: true, records: [record], updates: [], market_status: "NORMAL_OPEN", provider_status: "LIVE", provider_unavailable: false };
    const changed = { ...base, sequence: 2, reset: false, records: [], updates: [{ sequence: 2, symbol: symbols[0], fields: { price: 124.45, timestamp: stamp } }] };
    const closed = { ...base, sequence: 2, reset: false, records: [], updates: [], market_status: "CLOSED" };
    await route.fulfill({ contentType: "text/event-stream", body: [base, changed, changed, closed].map(frame => `data: ${JSON.stringify(frame)}\n\n`).join("") });
  });
  await page.goto("/stocks");
  await expect(page.getByText("₹124.45", { exact: true }).first()).toBeVisible();
  await expect(page.getByRole("status").filter({ hasText: "Market closed" })).toBeVisible();
  await expect.poll(() => connections).toBeGreaterThan(1);
  await expect(page.getByText("₹124.45", { exact: true }).first()).toBeVisible();
  const started = performance.now();
  await page.evaluate(({ key, stamp }) => {
    const channel = new BroadcastChannel("smartstock-market:" + key);
    channel.postMessage({ version: "mock-feed", from_sequence: 2, sequence: 3, reset: false, records: [], updates: [{ sequence: 3, symbol: key.split(",")[0], fields: { price: 125.45, timestamp: stamp } }], market_status: "NORMAL_OPEN", provider_status: "LIVE", provider_unavailable: false });
    channel.close();
  }, { key: subscription, stamp });
  await expect(page.getByText("₹125.45", { exact: true }).first()).toBeVisible();
  const latency = Math.round(performance.now() - started);
  console.log(testInfo.project.name, "mocked channel-frame-to-DOM ms", latency);
  await testInfo.attach("mock-update-latency", { body: JSON.stringify({ milliseconds: latency, scope: "mock BroadcastChannel frame through shared store to observed DOM; excludes provider and network" }), contentType: "application/json" });
});

test("unavailable IndexedDB and failed transport preserve a usable directory", async ({ page }) => {
  await page.addInitScript(() => { Object.defineProperty(window, "indexedDB", { get: () => { throw new Error("Test storage disabled"); } }); });
  await page.route("**/api/v1/market/events?**", route => route.fulfill({ status: 502, json: {} }));
  await page.route("**/api/v1/market/changes?**", route => route.fulfill({ status: 503, json: {} }));
  await page.goto("/stocks");
  await expect(cards(page).first()).toBeVisible();
  await expect(page.getByRole("status").filter({ hasText: "Reconnecting" })).toBeVisible();
  await expect(cards(page).first()).toBeVisible();
});

test("tabs share an identical subscription and recover after the leader closes", async ({ page, context }) => {
  await page.goto("/stocks");
  await expect(cards(page).first()).toBeVisible();
  await expect.poll(() => page.evaluate(async () => (await navigator.locks.query()).held?.filter(lock => lock.name?.startsWith("smartstock-market:")).length)).toBe(1);
  const follower = await context.newPage();
  await follower.goto("/stocks");
  await expect(cards(follower).first()).toBeVisible();
  await expect.poll(() => follower.evaluate(async () => (await navigator.locks.query()).held?.filter(lock => lock.name?.startsWith("smartstock-market:")).length)).toBe(1);
  await page.close();
  await expect.poll(() => follower.evaluate(async () => (await navigator.locks.query()).held?.filter(lock => lock.name?.startsWith("smartstock-market:")).length), { timeout: 15000 }).toBe(1);
  await expect(cards(follower).first()).toBeVisible();
});

test("controlled performance sample with 200ms directory/index delay", async ({ page }, testInfo) => {
  const first = await (await page.request.get("/api/v1/market/catalog")).json();
  let requests = 0, bytes = 0, streams = 0;
  await page.route("**/api/v1/market/catalog?**", async route => {
    requests++; const json = first; bytes += Buffer.byteLength(JSON.stringify(json));
    await new Promise(resolve => setTimeout(resolve, 200));
    await route.fulfill({ json });
  });
  await page.route("**/api/v1/stocks/indices", async route => {
    requests++; bytes += 2; await new Promise(resolve => setTimeout(resolve, 200)); await route.fulfill({ json: [] });
  });
  await page.route("**/api/v1/market/events?**", route => { streams++; return route.fulfill({ status: 403, json: {} }); });
  const metrics = [];
  for (let visit = 0; visit < 2; visit++) {
    requests = bytes = streams = 0;
    const start = performance.now();
    await page.goto("/stocks");
    await expect(cards(page).first()).toBeVisible();
    metrics.push({ visit, ms: Math.round(performance.now() - start), requests, payloadBytes: bytes, streams, cards: await cards(page).count(), heap: await page.evaluate(() => (performance as Performance & { memory?: { usedJSHeapSize: number } }).memory?.usedJSHeapSize ?? null) });
    if (!visit) await expect.poll(() => page.evaluate(async () => new Promise<number>(resolve => { const request = indexedDB.open("smartstock-market", 2); request.onsuccess = () => { const db = request.result; const count = db.transaction("pages").objectStore("pages").count(); count.onsuccess = () => { resolve(count.result); db.close(); }; }; }))).toBeGreaterThan(0);
  }
  console.log(testInfo.project.name, "market metrics", JSON.stringify(metrics));
  await testInfo.attach("performance", { body: JSON.stringify(metrics, null, 2), contentType: "application/json" });
});
