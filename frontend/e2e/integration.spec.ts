import { expect, test } from "@playwright/test";

test("register, research, simulated buy/sell and ledger reconcile through the real API", async ({
  page,
}, testInfo) => {
  test.setTimeout(60000);
  const errors: string[] = [];
  const orderKeys = new Map<string, string>();
  page.on("pageerror", (error) => errors.push(error.message));
  // Exercise the actual Next proxy; its upstream is the disposable fixture API.
  page.on("request", request => {
    if (request.url().includes("/api/v1/"))
      expect(new URL(request.url()).origin).toBe("http://127.0.0.1:3100");
    if (request.url().match(/\/orders\/(buy|sell)$/)) {
      const key = request.headers()["idempotency-key"];
      expect(key).toBeTruthy();
      orderKeys.set(new URL(request.url()).pathname, key);
    }
  });
  await page.goto("/register");
  await page
    .getByLabel("Full Name", { exact: true })
    .fill("Simulated Browser Researcher");
  await page
    .getByLabel("Work or Personal Email")
    .fill(`browser-${testInfo.project.name}-${Date.now()}@example.com`);
  await page
    .getByLabel("Password (8+ chars)", { exact: true })
    .fill("SimulatedTestPass123!");
  for (const checkbox of await page.getByRole("checkbox").all())
    await checkbox.check();
  await page.getByRole("button", { name: /Create.*Account/ }).click();
  await expect(page).toHaveURL(/\/onboarding$/);
  for (let step = 0; step < 3; step++)
    await page.getByRole("button", { name: "Continue", exact: true }).click();
  await page.route("**/api/v1/onboarding", (route) =>
    route.fulfill({ status: 503, json: { detail: "Explicit test failure" } }),
  );
  await page
    .getByRole("button", { name: "Enter SmartStock AI Dashboard" })
    .click();
  await expect(
    page.getByRole("alert").filter({ hasText: "could not be saved" }),
  ).toBeVisible();
  await expect(page).toHaveURL(/\/onboarding$/);
  await page.unroute("**/api/v1/onboarding");
  await page
    .getByRole("button", { name: "Enter SmartStock AI Dashboard" })
    .click();
  await expect(page).toHaveURL(/\/$/);
  const search = page.getByRole("combobox", { name: "Global stock search" });
  await search.fill("TATASTEEL");
  await expect(page.getByRole("option")).toContainText("DEVELOPMENT DATA");
  await search.press("ArrowDown");
  await search.press("Enter");
  await expect(
    page.getByRole("heading", { name: "TATASTEEL", exact: true }),
  ).toBeVisible();
  await page.getByText("Save to watchlist", { exact: true }).click();
  await page.getByLabel("New watchlist name").fill("Browser research");
  await page.getByRole("button", { name: "Create and save" }).click();
  await expect(page.getByRole("status").filter({ hasText: "TATASTEEL saved" })).toBeVisible();
  await page.goto("/watchlists");
  await page.reload();
  await expect(page.getByRole("heading", { name: "Browser research" })).toBeVisible();
  await expect(page.getByRole("link").filter({ hasText: "TATASTEEL" })).toBeVisible();
  await page.getByLabel("Watchlist name", { exact: true }).fill("Reviewed companies");
  await page.getByRole("button", { name: "Rename watchlist" }).click();
  await expect(page.getByRole("heading", { name: "Reviewed companies" })).toBeVisible();
  await page.getByRole("button", { name: "Remove TATASTEEL" }).click();
  await expect(page.getByText(/No companies saved yet/)).toBeVisible();
  await page.getByRole("button", { name: "Delete watchlist", exact: true }).click();
  await page.getByRole("button", { name: "Keep watchlist" }).click();
  await expect(page.getByRole("heading", { name: "Reviewed companies" })).toBeVisible();
  await page.getByRole("button", { name: "Delete watchlist", exact: true }).click();
  await page.getByRole("button", { name: "Confirm delete" }).click();
  await expect(page.getByText("Your research starts here")).toBeVisible();
  await page.goto("/stocks/TATASTEEL");
  await page.getByRole("button", { name: "Virtual Buy", exact: true }).click();
  const buy = page.getByRole("dialog", {
    name: "Virtual buy order for TATASTEEL",
  });
  await expect(buy).toBeVisible();
  await buy.getByLabel("Quantity of Shares").fill("2");
  const buyResponse = page.waitForResponse(
    (response) =>
      response.url().endsWith("/orders/buy") && response.status() === 201,
  );
  await buy.getByRole("button", { name: "Confirm Virtual BUY" }).click();
  await buyResponse;
  await expect(buy).toBeHidden();
  await page.getByRole("button", { name: "Virtual Sell", exact: true }).click();
  const sell = page.getByRole("dialog", {
    name: "Virtual sell order for TATASTEEL",
  });
  await sell.getByLabel("Quantity of Shares").fill("2");
  const sellResponse = page.waitForResponse(
    (response) =>
      response.url().endsWith("/orders/sell") && response.status() === 201,
  );
  await sell.getByRole("button", { name: "Confirm Virtual SELL" }).click();
  await sellResponse;
  await expect(sell).toBeHidden();
  const token = await page.evaluate(() =>
    localStorage.getItem("smartstock_access_token"),
  );
  const headers = { Authorization: `Bearer ${token}` };
  // Independently verify persisted orders through the proxy. Chromium's CDP body
  // retrieval can stall after route interception is removed, despite UI completion.
  const ordersResponse = await page.request.get("/api/v1/orders", { headers });
  expect(ordersResponse.ok()).toBe(true);
  const orders = await ordersResponse.json();
  expect(orders).toHaveLength(2);
  const bought = orders.find((order: { order_type: string }) => order.order_type === "BUY");
  const sold = orders.find((order: { order_type: string }) => order.order_type === "SELL");
  expect(bought.is_virtual).toBe(true);
  expect(sold.is_virtual).toBe(true);
  expect(sold.total_amount_paise).toBe(bought.total_amount_paise);
  const replay = await page.request.post("/api/v1/orders/buy", {
    headers: { ...headers, "Idempotency-Key": orderKeys.get("/api/v1/orders/buy")! },
    data: { symbol: "TATASTEEL", quantity: 2 },
  });
  expect(replay.status()).toBe(201);
  expect((await replay.json()).id).toBe(bought.id);
  const balance = await page.request.get(
    "/api/v1/wallet/balance",
    { headers },
  );
  expect((await balance.json()).balance_paise).toBe(50000);
  const holdings = await page.request.get(
    "/api/v1/portfolio/holdings",
    { headers },
  );
  expect(await holdings.json()).toEqual([]);
  await page.goto("/wallet");
  await expect(
    page.getByRole("heading", { name: "Virtual Wallet & Audit Ledger" }),
  ).toBeVisible();
  await expect(page.getByText("VIRTUAL_BUY", { exact: true })).toBeVisible();
  await expect(page.getByText("VIRTUAL_SELL", { exact: true })).toBeVisible();
  expect(errors).toEqual([]);
});
