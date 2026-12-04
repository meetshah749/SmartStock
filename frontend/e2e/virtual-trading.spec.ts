import { expect, test } from "@playwright/test";

test("virtual fees, ambiguous limit retry, reservations, cancellation and equity reconcile", async ({ page }, testInfo) => {
  test.setTimeout(90000);
  const errors: string[] = [];
  page.on("pageerror", error => errors.push(error.message));
  const response = await page.request.post("/api/v1/auth/register", { data: {
    email: `limits-${testInfo.project.name}-${Date.now()}@example.com`, password: "FixturePassword123!",
    full_name: "Explicit virtual trader", terms_of_service: true, privacy_policy: true, risk_disclaimer: true,
  } });
  expect(response.status()).toBe(201);
  const headers = {}; // API requests use the browser context session cookies.
  await page.goto("/portfolio");
  await page.getByRole("tab", { name: "Paper trading", exact: true }).click();
  const book = page.locator("section").filter({ has: page.getByRole("heading", { name: "Virtual order book", exact: true }) });
  await expect(book.getByText("No limit intents yet.")).toBeVisible();
  await book.locator("summary").filter({ hasText: "Simulation charges" }).click();
  await book.getByLabel("Flat fee (paise)").fill("5");
  await book.getByRole("button", { name: "Save simulation charges" }).click();
  await expect(book.locator("summary")).toContainText("version 1");
  await book.getByLabel("Limit symbol").fill("TATASTEEL");
  await book.getByLabel("Limit quantity").fill("2");
  await book.getByLabel("Limit price (INR)").fill("150");
  const keys: string[] = [];
  await page.route("**/api/v1/orders/limits", async route => {
    if (route.request().method() !== "POST") return route.continue();
    keys.push(route.request().postDataJSON().client_key);
    const upstream = await route.fetch();
    expect(upstream.status()).toBe(201);
    // The server committed, but the first response is lost to this caller.
    await route.fulfill({ status: 503, json: { detail: "Explicit ambiguous fixture response" } });
  }, { times: 1 });
  await book.getByRole("button", { name: "Reserve limit intent" }).click();
  await expect(book.getByRole("alert")).toContainText("Explicit ambiguous fixture response");
  page.on("request", request => {
    if (request.url().endsWith("/api/v1/orders/limits") && request.method() === "POST") keys.push(request.postDataJSON().client_key);
  });
  await book.getByRole("button", { name: "Reserve limit intent" }).click();
  await expect(book.getByText("BUY 2 TATASTEEL", { exact: false })).toContainText("PENDING");
  expect(keys).toHaveLength(2);
  expect(keys[0]).toBe(keys[1]);
  let balance = (await page.request.get("/api/v1/wallet/balance", { headers }));
  expect((await balance.json()).available_paise).toBe(19995);
  await page.goto("/wallet");
  await expect(page.getByText("Total ₹500.00 · Reserved ₹300.05")).toBeVisible();
  await page.goto("/portfolio");
  await page.getByRole("tab", { name: "Paper trading", exact: true }).click();
  const blocked = await page.request.post("/api/v1/orders/buy", { headers, data: { symbol: "TATASTEEL", quantity: 2 } });
  expect(blocked.status()).toBe(400);
  await book.getByRole("button", { name: "Evaluate TATASTEEL" }).click();
  await expect(book.getByRole("status")).toContainText("Limit has not crossed");
  await book.getByRole("button", { name: "Cancel TATASTEEL intent" }).click();
  await expect(book.getByText("BUY 2 TATASTEEL", { exact: false })).toContainText("CANCELLED");
  await book.getByLabel("Limit symbol").fill("TATASTEEL");
  await book.getByLabel("Limit quantity").fill("2");
  await book.getByLabel("Limit price (INR)").fill("160");
  await book.getByRole("button", { name: "Reserve limit intent" }).click();
  await page.reload();
  await page.getByRole("tab", { name: "Paper trading", exact: true }).click();
  await book.getByRole("button", { name: "Evaluate TATASTEEL" }).click();
  await expect(book.getByText(/BUY 2 TATASTEEL.*FILLED/)).toBeVisible();
  const orders = await (await page.request.get("/api/v1/orders", { headers })).json();
  expect(orders).toHaveLength(1);
  expect(orders[0].fee_paise).toBe(5);
  expect(orders[0].provenance.data_status).toBe("DEVELOPMENT DATA");
  balance = await page.request.get("/api/v1/wallet/balance", { headers });
  expect((await balance.json()).balance_paise).toBe(18995);
  await book.getByRole("button", { name: "Save equity observation" }).click();
  await expect(book.getByText(/Equity.*499\.95/)).toBeVisible();
  const snapshots = await (await page.request.get("/api/v1/portfolio/snapshots", { headers })).json();
  expect(snapshots[0].equity_paise).toBe(49995);
  expect(snapshots[0].positions[0].data_status).toBe("DEVELOPMENT DATA");
  for (const width of [390, 768, 1440]) {
    await page.setViewportSize({ width, height: 1000 });
    await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  }
  await page.setViewportSize({ width: 390, height: 1000 });
  for (const theme of ["light", "dark"]) {
    await page.evaluate(theme => { document.documentElement.classList.remove("light", "dark"); document.documentElement.classList.add(theme); }, theme);
    await page.screenshot({ path: testInfo.outputPath(`virtual-order-book-mobile-${theme}.png`), fullPage: true });
  }
  await page.goto("/stocks/TATASTEEL");
  await page.getByRole("button", { name: "Virtual Sell", exact: true }).click();
  const dialog = page.getByRole("dialog", { name: "Virtual sell order for TATASTEEL" });
  await expect(dialog.getByText(/Estimated simulation charges:.*0\.05/)).toBeVisible();
  await dialog.getByLabel("Quantity of Shares").fill("2");
  await dialog.getByRole("button", { name: "Confirm Virtual SELL" }).click();
  await expect(dialog).toBeHidden();
  expect((await (await page.request.get("/api/v1/wallet/balance", { headers })).json()).balance_paise).toBe(49990);
  await page.goto("/portfolio");
  await page.getByRole("tab", { name: "Paper trading", exact: true }).click();
  await page.getByText("Reset virtual account", { exact: true }).click();
  await page.getByLabel("Type RESET VIRTUAL ACCOUNT to confirm").fill("RESET VIRTUAL ACCOUNT");
  const reset = page.waitForResponse(response => response.url().endsWith("/portfolio/reset") && response.status() === 200);
  await page.getByRole("button", { name: "Archive and reset paper account", exact: true }).click();
  await reset;
  expect((await (await page.request.get("/api/v1/wallet/balance", { headers })).json()).balance_paise).toBe(50000);
  expect((await (await page.request.get("/api/v1/orders", { headers })).json())).toHaveLength(2);
  const archives = await (await page.request.get("/api/v1/documents/reports", { headers })).json();
  expect(archives[0].data.kind).toBe("simulation_reset");
  expect(errors).toEqual([]);
});
