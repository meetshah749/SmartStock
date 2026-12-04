import { expect, test } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

test("research and portfolio tabs preserve state and support keyboard navigation", async ({ page }, testInfo) => {
  const registered = await page.request.post("/api/v1/auth/register", { data: {
    email: `slate-tabs-${testInfo.project.name}-${Date.now()}@example.com`, password: "FixturePassword123!",
    full_name: "Design acceptance fixture", terms_of_service: true, privacy_policy: true, risk_disclaimer: true,
  } });
  expect(registered.status()).toBe(201);
  await page.goto("/stocks/TATASTEEL");
  const overview = page.getByRole("tab", { name: "Overview", exact: true });
  await overview.focus();
  await overview.press("ArrowRight");
  await expect(page.getByRole("tab", { name: "Technicals", exact: true })).toBeFocused();
  await expect(page.getByRole("tabpanel", { name: "Technicals", exact: true })).toBeVisible();
  await page.getByRole("tab", { name: "Statements", exact: true }).click();
  await page.getByLabel("Statement scope", { exact: true }).selectOption("standalone");
  await page.getByRole("tab", { name: "News", exact: true }).click();
  await page.getByRole("tab", { name: "Statements", exact: true }).click();
  await expect(page.getByLabel("Statement scope", { exact: true })).toHaveValue("standalone");
  await page.getByRole("tab", { name: "Statements", exact: true }).press("End");
  await expect(page.getByRole("tab", { name: "AI insights", exact: true })).toBeFocused();
  await expect(page.getByRole("tabpanel", { name: "AI insights", exact: true })).toContainText("Evaluated model");
  await page.goto("/portfolio");
  await page.getByRole("tab", { name: "Paper trading", exact: true }).click();
  await page.getByLabel("Limit symbol", { exact: true }).fill("TATASTEEL");
  await page.getByRole("tab", { name: "Risk analysis", exact: true }).click();
  await page.getByRole("tab", { name: "Paper trading", exact: true }).click();
  await expect(page.getByLabel("Limit symbol", { exact: true })).toHaveValue("TATASTEEL");
});

test("redesigned routes fit all target widths and pass automated accessibility checks", async ({ page }, testInfo) => {
  test.setTimeout(180000);
  const errors: string[] = [];
  page.on("pageerror", error => errors.push(error.message));
  const registered = await page.request.post("/api/v1/auth/register", { data: {
    email: `slate-a11y-${testInfo.project.name}-${Date.now()}@example.com`, password: "FixturePassword123!",
    full_name: "Design acceptance fixture", terms_of_service: true, privacy_policy: true, risk_disclaimer: true,
  } });
  expect(registered.status()).toBe(201);
  for (const route of ["/stocks/TATASTEEL", "/portfolio", "/wallet", "/profile", "/compare", "/onboarding", "/login", "/register", "/forgot-password", "/reset-password", "/verify-email"]) {
    await page.goto(route);
    await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
    await page.evaluate(() => document.fonts.ready);
    for (const width of [1440, 1024, 768, 390]) {
      await page.setViewportSize({ width, height: 1000 });
      for (const theme of ["light", "dark"]) {
        await page.evaluate(theme => { document.documentElement.classList.remove("light", "dark"); document.documentElement.classList.add(theme); }, theme);
        await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
        if (width === 390 && testInfo.project.name === "chromium") {
          const results = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21aa"]).analyze();
          expect(results.violations.map(v => ({ id: v.id, targets: v.nodes.map(n => n.target) }))).toEqual([]);
          await page.screenshot({ path: testInfo.outputPath(`${route.replaceAll("/", "-")}-${theme}.png`), fullPage: true });
        }
      }
    }
  }
  expect(errors).toEqual([]);
});
