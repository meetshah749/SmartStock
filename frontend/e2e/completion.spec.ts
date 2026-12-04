import { expect, test } from "@playwright/test";
import { readFile } from "node:fs/promises";
import AxeBuilder from "@axe-core/playwright";

test("saved strategies reports exports preferences and HttpOnly session security through the real proxy", async ({ page, context }, testInfo) => {
  test.setTimeout(180000);
  const errors: string[] = [];
  page.on("pageerror", error => errors.push(error.message));
  const registration = await page.request.post("/api/v1/auth/register", { data: { email: `completion-${testInfo.project.name}-${Date.now()}@example.com`, password: "FixturePassword123!", full_name: "Completion fixture researcher", terms_of_service: true, privacy_policy: true, risk_disclaimer: true } });
  expect(registration.status()).toBe(201);
  const response = await registration.json();
  expect(response.access_token).toBeUndefined(); expect(response.refresh_token).toBeUndefined();
  const cookies = (await context.cookies()).filter(cookie => ["smartstock_session", "smartstock_refresh"].includes(cookie.name));
  expect(cookies).toHaveLength(2);
  expect(cookies.every(cookie => cookie.httpOnly && cookie.sameSite === "Strict")).toBe(true);
  const csrf = await page.request.post("/api/v1/orders/buy", { headers: { Origin: "https://attacker.example" }, data: { symbol: "TATASTEEL", quantity: 1 } });
  expect(csrf.status()).toBe(403);
  await context.clearCookies({ name: "smartstock_session" });
  const renewed = await page.request.get("/api/v1/auth/me");
  expect(renewed.status()).toBe(200);
  await page.goto("/backtesting");
  await page.getByLabel("Strategy name", { exact: true }).fill("Reusable research");
  await page.getByRole("button", { name: "Save new strategy", exact: true }).click();
  await page.getByRole("button", { name: "Load Reusable research", exact: true }).click();
  await page.getByLabel("Strategy name", { exact: true }).fill("Edited research");
  await page.getByRole("button", { name: "Update selected strategy", exact: true }).click();
  await expect(page.getByRole("button", { name: "Load Edited research", exact: true })).toBeVisible();
  const strategyDownload = page.waitForEvent("download");
  await page.getByRole("button", { name: "Export Edited research", exact: true }).click();
  const strategy = await strategyDownload;
  const strategyPath = await strategy.path();
  expect(JSON.parse(await readFile(strategyPath!, "utf8")).version).toBe(2);
  await page.getByLabel("Import strategy JSON").setInputFiles(strategyPath!);
  await expect(page.getByRole("button", { name: "Load Edited research", exact: true })).toHaveCount(2);
  await page.reload();
  await expect(page.getByRole("button", { name: "Load Edited research", exact: true })).toHaveCount(2);
  const fixtureRun = await page.request.post("/api/v1/backtesting/run", { data: { symbol: "TATASTEEL", exchange: "NSE", start_date: "2024-01-01", end_date: "2024-03-01", initial_capital: "10000", strategy: { type: "buy_hold" }, allow_development_data: true } });
  expect(fixtureRun.status()).toBe(200);
  await page.reload();
  await page.getByRole("button", { name: "Reuse run settings", exact: true }).click();
  await expect(page.getByLabel("Start date", { exact: true })).toHaveValue("2024-01-01");
  const rerun = page.waitForResponse(response => response.url().endsWith("/backtesting/run") && response.status() === 200);
  await page.getByRole("button", { name: "Run Backtest", exact: true }).click();
  await rerun;
  await expect(page.getByRole("status").filter({ hasText: "Hypothetical deterministic weekday calendar" })).toBeVisible();
  const runDownload = page.waitForEvent("download");
  await page.getByRole("button", { name: "Export result JSON", exact: true }).click();
  expect(JSON.parse(await readFile((await (await runDownload).path())!, "utf8")).data.is_fixture).toBe(true);

  await page.goto("/reports");
  await page.getByLabel("Report name").fill("Saved fixture research");
  await page.getByLabel("Report symbol").fill("TATASTEEL");
  await page.getByLabel("Your research notes").fill("=1+1 <script>source injection fixture</script>");
  await page.getByRole("button", { name: "Save research report", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Saved fixture research", exact: true })).toBeVisible();
  for (const format of ["JSON", "CSV", "PDF"]) {
    const pending = page.waitForEvent("download");
    await page.getByRole("button", { name: `Export ${format}`, exact: true }).click();
    const download = await pending; const bytes = await readFile((await download.path())!);
    if (format === "PDF") expect(bytes.subarray(0, 5).toString()).toBe("%PDF-");
    if (format === "CSV") expect(bytes.toString()).toContain("'=1+1");
    if (format === "JSON") expect(JSON.parse(bytes.toString()).data.data.quote.data_status).toBe("DEVELOPMENT DATA");
  }
  await page.getByLabel("Ask about saved report fields").fill("Show price and source");
  await page.getByRole("button", { name: "Explain saved report", exact: true }).click();
  await expect(page.getByRole("status").filter({ hasText: "quote.price: 155" })).toBeVisible();
  await page.reload();
  await page.getByRole("button", { name: "Open Saved fixture research", exact: true }).click();
  await expect(page.getByText("User-authored notes:", { exact: false })).toContainText("source injection fixture");
  await page.getByRole("button", { name: "Delete Saved fixture research", exact: true }).click();
  await expect(page.getByText("No saved reports yet.", { exact: true })).toBeVisible();

  await page.goto("/profile");
  await page.getByLabel("Preferred workspace").selectOption("portfolio");
  await page.getByLabel("News order").selectOption("oldest");
  await page.getByLabel("Default statement scope").selectOption("standalone");
  await page.getByLabel("Default prediction sessions").selectOption("20");
  await page.getByRole("button", { name: "Save research defaults" }).click();
  await expect(page.getByRole("status").filter({ hasText: "Research defaults saved." })).toBeVisible();
  await page.reload();
  await expect(page.getByLabel("Default prediction sessions")).toHaveValue("20");
  await page.goto("/");
  await expect(page.getByRole("link", { name: "Open your preferred portfolio workspace" })).toBeVisible();
  await page.goto("/stocks/TATASTEEL");
  await page.getByRole("tab", { name: "Statements", exact: true }).click();
  await expect(page.getByRole("combobox", { name: "Statement scope", exact: true })).toHaveValue("standalone");
  await page.getByRole("tab", { name: "AI insights", exact: true }).click();
  await expect(page.getByRole("combobox", { name: "Prediction horizon", exact: true })).toHaveValue("20");
  await page.goto("/alerts");
  await page.getByLabel("Symbol", { exact: true }).fill("TATASTEEL");
  await page.getByLabel("Alert metric").selectOption("volume");
  await page.getByLabel("Threshold (metric units)").fill("1000000");
  await page.getByRole("button", { name: "Create alert", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Alert rules (1)" })).toBeVisible();
  expect(await page.evaluate(() => Object.keys(localStorage).filter(key => key.includes("token")))).toEqual([]);
  for (const route of ["/reports", "/backtesting", "/profile"]) {
    await page.goto(route);
    await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
    for (const width of [390, 768, 1440]) { await page.setViewportSize({ width, height: 1000 }); await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true); }
    await page.setViewportSize({ width: 390, height: 1000 });
    for (const theme of ["light", "dark"]) {
      if (!(await page.locator("html").getAttribute("class"))?.split(" ").includes(theme)) await page.getByRole("button", { name: "Toggle Theme", exact: true }).click();
      await expect(page.locator("html")).toHaveClass(new RegExp(theme));
      await page.evaluate(() => { if (document.activeElement instanceof HTMLElement) document.activeElement.blur(); window.scrollTo(0, 0); });
      if (testInfo.project.name === "chromium") {
        const result = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21aa"]).analyze();
        expect(result.violations.map(violation => ({ id: violation.id, targets: violation.nodes.map(node => node.target) }))).toEqual([]);
      }
      await page.screenshot({ path: testInfo.outputPath(`${route.slice(1)}-${theme}-mobile.png`), fullPage: true });
    }
  }
  await page.request.post("/api/v1/auth/logout", { data: {} });
  expect((await page.request.get("/api/v1/auth/me")).status()).toBe(401);
  await page.reload(); await expect(page).toHaveURL(/\/login\?/);
  expect(errors).toEqual([]);
});
