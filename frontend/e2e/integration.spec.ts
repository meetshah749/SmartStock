import { expect, test } from "@playwright/test";

test("register, research, simulated buy/sell and ledger reconcile through the real API", async ({
  page,
}, testInfo) => {
  test.setTimeout(60000);
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  // Forward to the disposable benchmark API. Responses are genuine backend
  // results, not mocked successes; all writes stay in its temporary database.
  await page.route("**/api/v1/**", async (route) => {
    const url = new URL(route.request().url());
    const response = await route.fetch({
      url: `http://127.0.0.1:8011${url.pathname}${url.search}`,
    });
    await route.fulfill({ response });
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
  const bought = await (await buyResponse).json();
  expect(bought.is_virtual).toBe(true);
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
  const sold = await (await sellResponse).json();
  expect(sold.total_amount_paise).toBe(bought.total_amount_paise);
  await expect(sell).toBeHidden();
  const token = await page.evaluate(() =>
    localStorage.getItem("smartstock_access_token"),
  );
  const headers = { Authorization: `Bearer ${token}` };
  const balance = await page.request.get(
    "http://127.0.0.1:8011/api/v1/wallet/balance",
    { headers },
  );
  expect((await balance.json()).balance_paise).toBe(50000);
  const holdings = await page.request.get(
    "http://127.0.0.1:8011/api/v1/portfolio/holdings",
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
