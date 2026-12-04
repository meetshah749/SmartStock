import { expect, test } from "@playwright/test";

test("owned research imports, saved screens, alerts and truthful risk through the real proxy", async ({ page }, testInfo) => {
  test.setTimeout(90000);
  const errors: string[] = [];
  page.on("pageerror", error => errors.push(error.message));
  const registered = await page.request.post("/api/v1/auth/register", { data: {
    email: `workspace-${testInfo.project.name}-${Date.now()}@example.com`,
    password: "FixturePassword123!", full_name: "Explicit fixture researcher",
    terms_of_service: true, privacy_policy: true, risk_disclaimer: true,
  } });
  expect(registered.status()).toBe(201);
  const session = await registered.json();
  expect(session.access_token).toBeUndefined();
  expect(session.refresh_token).toBeUndefined();
  await page.goto("/stocks/TATASTEEL");
  await page.getByRole("tab", { name: "Statements", exact: true }).click();
  const research = page.locator("main");
  await expect(research.getByText("No authorized statements available", { exact: false })).toBeVisible();
  await research.getByText("Import an authorized source record", { exact: true }).click();
  const statement = { kind: "income", period_type: "annual", period_start: "2024-04-01", period_end: "2025-03-31",
    published_at: "2025-05-01T00:00:00Z", currency: "INR", scale: "10000000", scope: "consolidated",
    provider: "Explicit browser fixture", source_url: "https://example.com/browser-fixture", version: "fixture-v1",
    values: { revenue: "100", net_income: "10" }, is_fixture: true };
  await research.getByLabel("Source record JSON").fill(JSON.stringify(statement));
  await research.getByLabel("I am authorized to import").check();
  await research.getByRole("button", { name: "Import source", exact: true }).click();
  await expect(research.getByRole("status").filter({ hasText: "Source imported" })).toBeVisible();
  await expect(research.getByText("No authorized statements available", { exact: false })).toBeVisible();
  await research.getByLabel("Include labelled fixtures").check();
  await research.locator("summary").filter({ hasText: "Ended 2025-03-31" }).click();
  await expect(research.getByText("1000000000", { exact: true })).toBeVisible();
  await expect(research.getByText("100000000", { exact: true })).toBeVisible();

  await research.getByLabel("Record type").selectOption("article");
  await research.getByLabel("Source record JSON").fill(JSON.stringify({ title: "Explicit browser fixture earnings report",
    excerpt: "Synthetic test excerpt only.", source: "Browser fixture", url: "https://example.com/browser-fixture-news",
    published_at: "2025-05-01T00:00:00Z", is_fixture: true }));
  await research.getByRole("button", { name: "Import source", exact: true }).click();
  await page.getByRole("tab", { name: "News", exact: true }).click();
  await expect(research.getByRole("link", { name: "Explicit browser fixture earnings report" })).toBeVisible();
  await page.getByRole("tab", { name: "AI insights", exact: true }).click();
  await research.getByLabel("Prediction horizon").selectOption("20");
  await expect(research.getByRole("heading", { name: "Evaluated model", exact: true })).toBeVisible();
  await expect(page.getByRole("tabpanel", {name: "AI insights", exact: true}).getByText(/No eligible|No trusted evaluated model|not configured/i).first()).toBeVisible();

  await page.goto("/screener");
  await page.getByLabel("Company or symbol").fill("TATASTEEL");
  await page.getByLabel("Minimum price", { exact: true }).fill("1");
  await page.getByRole("button", { name: "Run screener", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Matches (1)" })).toBeVisible();
  await page.getByLabel("Screen name").fill("Browser saved screen");
  await page.getByRole("button", { name: "Save current filters" }).click();
  await expect(page.getByRole("button", { name: /Browser saved screen.*Load filters/ })).toBeVisible();
  await page.reload();
  await page.getByRole("button", { name: /Browser saved screen.*Load filters/ }).click();
  await expect(page.getByLabel("Company or symbol")).toHaveValue("TATASTEEL");
  await expect(page.getByLabel("Minimum price", { exact: true })).toHaveValue("1");
  await page.getByLabel("Two to six comma-separated symbols").fill("TATASTEEL,TCS");
  await page.getByRole("button", { name: "Compare", exact: true }).click();
  await expect(page.getByRole("link", { name: "TCS", exact: true }).last()).toBeVisible();
  await page.getByRole("button", { name: "Delete Browser saved screen" }).click();
  await expect(page.getByRole("button", { name: /Browser saved screen.*Load filters/ })).toHaveCount(0);

  await page.goto("/alerts");
  await page.getByLabel("Symbol", { exact: true }).fill("TATASTEEL");
  await page.getByLabel("Threshold (metric units)").fill("150");
  await page.getByRole("button", { name: "Create alert", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Alert rules (1)" })).toBeVisible();
  await page.reload();
  await expect(page.getByRole("heading", { name: "Alert rules (1)" })).toBeVisible();
  await page.getByRole("button", { name: "Evaluate now" }).click();
  await expect(page.getByRole("status").filter({ hasText: "0 new crossings; 1 unavailable quotes" })).toBeVisible();
  await page.getByLabel("In-app events").uncheck();
  await page.getByRole("button", { name: "Save preferences" }).click();
  await expect(page.getByRole("status").filter({ hasText: "Saved." })).toBeVisible();
  await page.reload();
  await expect(page.getByLabel("In-app events")).not.toBeChecked();
  await page.getByRole("button", { name: "Process pending email" }).click();
  await expect(page.getByRole("status").filter({ hasText: /disabled|not configured/ })).toBeVisible();
  await page.getByRole("button", { name: "Delete alert" }).click();
  await expect(page.getByText("No alert rules yet.")).toBeVisible();

  await page.goto("/portfolio");
  await page.getByRole("tab", { name: "Risk analysis", exact: true }).click();
  await page.getByRole("button", { name: "Calculate current-weight scenario" }).click();
  await expect(page.getByRole("status").filter({ hasText: "EMPTY" })).toBeVisible();
  await expect(page.getByText("No holdings; risk ratios are unavailable rather than zero risk estimates.", { exact: false })).toBeVisible();
  await page.goto("/stocks/TATASTEEL");
  await page.getByRole("tab", { name: "News", exact: true }).click();
  await page.getByRole("button", { name: "Sync Marketaux news", exact: true }).click();
  await expect(page.getByRole("status").filter({ hasText: "Marketaux: UNCONFIGURED" })).toBeVisible();
  for (const route of ["/screener", "/alerts", "/stocks/TATASTEEL"]) {
    await page.goto(route);
    await expect(page.locator("main")).toBeVisible();
    for (const width of [390, 768, 1440]) {
      await page.setViewportSize({ width, height: 1000 });
      for (const theme of ["light", "dark"]) {
        await page.evaluate(theme => {
          document.documentElement.classList.remove("light", "dark");
          document.documentElement.classList.add(theme);
        }, theme);
        await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
        if (width === 390) await page.screenshot({ path: testInfo.outputPath(`${route.replaceAll("/", "-")}-${theme}.png`), fullPage: true });
      }
    }
  }
  expect(errors).toEqual([]);
});
