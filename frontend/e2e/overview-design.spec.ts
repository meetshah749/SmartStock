import { expect, test } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

test("redesigned overview shows owned virtual cash and provider history across themes and screen sizes", async ({ page }, testInfo) => {
  test.setTimeout(120000);
  const errors: string[] = [];
  page.on("pageerror", error => errors.push(error.message));
  const response = await page.request.post("/api/v1/auth/register", { data: { email: `design-${testInfo.project.name}-${Date.now()}@example.com`, password: "DesignFixture123!", full_name: "Design acceptance researcher", terms_of_service: true, privacy_policy: true, risk_disclaimer: true } });
  expect(response.status()).toBe(201);
  await page.goto("/");
  const market = page.getByRole("region", { name: "Market pulse", exact: true });
  await expect(market.getByRole("img", { name: /historical closing prices/ })).toBeVisible();
  await expect(market).toContainText("DEVELOPMENT DATA");
  await expect(page.getByRole("region", { name: "Available virtual cash", exact: true })).toContainText("₹500.00");
  for (const theme of ["light", "dark"]) {
    if (!(await page.locator("html").getAttribute("class"))?.split(" ").includes(theme)) await page.getByRole("button", { name: "Toggle Theme", exact: true }).click();
    for (const width of [1440, 768, 390]) {
      await page.setViewportSize({ width, height: 1000 });
      await page.evaluate(() => { if (document.activeElement instanceof HTMLElement) document.activeElement.blur(); window.scrollTo(0, 0); });
      await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
      if (testInfo.project.name === "chromium") {
        const result = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21aa"]).analyze();
        expect(result.violations.map(item => ({ id: item.id, targets: item.nodes.map(node => node.target) }))).toEqual([]);
      }
      await page.screenshot({ path: testInfo.outputPath(`overview-${theme}-${width}.png`), fullPage: true });
    }
  }
  expect(errors).toEqual([]);
});
