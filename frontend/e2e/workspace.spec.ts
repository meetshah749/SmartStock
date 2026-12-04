import { expect, test, type Page } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import { csvText } from "../lib/csv";

// All market values and accounts here are explicit test simulations. No live API
// writes, production database, provider credentials or email delivery are used.
const stock = {
  symbol: "TCS",
  company_name: "Tata Consultancy Services (test fixture)",
  exchange: "NSE",
  price: 100,
  currency: "INR",
  change_percent: 1.25,
  data_status: "SIMULATED TEST DATA",
};
const index = {
  ...stock,
  symbol: "NIFTY50",
  name: "Nifty 50",
  source: "Simulated browser fixture",
  timestamp: "2026-12-03T10:00:00Z",
};
const user = {
  id: "test-user",
  full_name: "Simulated Researcher",
  email: "simulated@example.com",
  is_active: true,
  is_verified: true,
  is_admin: false,
  wallet_balance_paise: 50000,
  wallet_balance_rupees: 500,
  created_at: "2026-12-03T10:00:00Z",
};

async function fixtureApi(page: Page) {
  await page.route("**/api/v1/**", async (route) => {
    const path = new URL(route.request().url()).pathname;
    if (path.endsWith("/auth/me") && !(route.request().headers()["cookie"] || "").includes("smartstock_test_session=1")) { await route.fulfill({ status: 401, json: { detail: "Explicit logged-out fixture" } }); return; }
    if (path.endsWith("/documents/preferences")) { await route.fulfill({ json: { home_view: "overview", news_sort: "newest", statement_scope: "consolidated", default_horizon: 5 } }); return; }
    if (path.endsWith("/market/catalog")) {
      await route.fulfill({ json: { records: [{ ...stock, instrument_id: "NSE:TCS", sector: "Technology", listing_exchanges: ["NSE"] }], next_cursor: null, total: 1, directory_version: "explicit-browser-fixture" } });
      return;
    }

    if (path.endsWith("/orders/fees")) {
      await route.fulfill({ json: { version: 0, flat_paise: 0, basis_points: 0, methodology: "Explicit free test simulation" } });
      return;
    }
    // New sourced-workspace routes need their actual envelopes. Returning [] for
    // an object contract crashes the authenticated research component.
    if (path.startsWith("/api/v1/research/")) {
      const data = path.endsWith("/shareholding") ? { snapshots: [] } : path.endsWith("/statements") ? { statements: [] }
        : path.endsWith("/news") ? { articles: [] }
        : path.endsWith("/peers") ? { symbols: [] }
        : path.endsWith("/intelligence") ? { score: null, coverage: 0, status: "UNAVAILABLE", methodology: "Explicit test fixture: no sourced inputs." }
        : { status: "UNAVAILABLE", notice: "No trained fixture model" };
      await route.fulfill({ json: data });
      return;
    }
    if (path.endsWith("/prediction")) {
      await route.fulfill({
        status: 503,
        json: { detail: "No trained fixture model" },
      });
      return;
    }
    const data = path.endsWith("/wallet/balance") ? { balance_paise: 50000, available_paise: 50000, reserved_paise: 0, currency: "INR" } : path.endsWith("/stocks/indices")
      ? [index]
      : path.endsWith("/stocks/search")
        ? [stock]
        : path.endsWith("/stocks/universe")
          ? [{ ...stock, sector: "Technology", listing_exchanges: ["NSE"] }]
          : path.endsWith("/stocks")
            ? [stock]
            : path.endsWith("/auth/me")
              ? user
              : path.endsWith("/portfolio")
                ? {
                    total_invested_rupees: 0,
                    current_value_rupees: 0,
                    unrealized_pnl_rupees: 0,
                    unrealized_pnl_percent: 0,
                    realized_pnl_rupees: 0,
                    wallet_balance_rupees: 500,
                    holdings_count: 0,
                  }
                : path.endsWith("/users/me/profile")
                  ? {}
                  : path.endsWith("/stocks/TCS")
                    ? {
                        ...stock,
                        sector: "Technology",
                        description:
                          "Explicitly simulated browser test company.",
                        quote: {
                          ...stock,
                          change: 1.25,
                          open: 99,
                          high: 101,
                          low: 98,
                          prev_close: 98.75,
                          volume: 1000,
                          timestamp: index.timestamp,
                        },
                      }
                    : path.endsWith("/indicators")
                      ? { indicators: {} }
                      : [];
    await route.fulfill({ json: data });
  });
}

test.beforeEach(async ({ page }) => {
  await fixtureApi(page);
});

test("CSV export escapes quoted text and formula-like cells while retaining numeric debits", () => {
  expect(csvText([["=1+1", 'contains,"quote"', -1.25, null]])).toBe('"\'=1+1","contains,""quote""",-1.25,""');
  expect(csvText([["\t@fixture", "safe"], ["next", 0]])).toBe('"\'\t@fixture","safe"\r\n"next",0');
});

test("overview exposes the three existing tasks and provider provenance", async ({
  page,
}) => {
  await page.goto("/");
  await expect(
    page.getByRole("heading", { name: "Overview", exact: true }),
  ).toBeVisible();
  for (const name of [
    "Research a stock",
    "Review your portfolio",
    "Test a strategy",
  ])
    await expect(
      page.getByRole("link", { name: new RegExp(name) }),
    ).toBeVisible();
  await expect(
    page.getByRole("region", { name: "Market indices" }),
  ).toContainText("SIMULATED TEST DATA");
  await expect(
    page.getByText("Your authorized source imports.", {
      exact: false,
    }),
  ).toBeVisible();
  await page
    .getByRole("navigation", { name: "Main navigation" })
    .getByRole("link", { name: "Markets", exact: true })
    .click();
  await expect(page).toHaveURL(/\/stocks$/);
  await expect(
    page.getByRole("link", { name: "Markets", exact: true }),
  ).toHaveAttribute("aria-current", "page");
});

test("overview chart uses source observations, supports inspection and keeps unavailable data honest", async ({ page }) => {
  await page.route("**/api/v1/stocks/*/prices?**", async route => {
    const isTcs = new URL(route.request().url()).pathname.includes("/TCS/");
    await route.fulfill({ json: [0, 1, 2].map(index => ({ timestamp: `2024-01-0${index + 1}T09:00:00Z`, close: (isTcs ? 200 : 100) + index * 5, source: "Explicit overview browser fixture", data_status: "SIMULATED TEST DATA" })) });
  });
  await page.goto("/");
  const chart = page.getByRole("region", { name: "Market pulse", exact: true });
  await expect(chart.getByRole("img", { name: /historical closing prices/ })).toHaveAttribute("aria-label", /TATASTEEL historical closing prices, 3 source observations/);
  await expect(chart).toContainText("₹110.00");
  await expect(chart).toContainText("SIMULATED TEST DATA");
  await chart.getByRole("slider", { name: "Inspect historical observation" }).focus();
  await page.keyboard.press("Home");
  await expect(chart).toContainText("₹100.00");
  await chart.getByRole("combobox", { name: "Focus instrument", exact: true }).selectOption("TCS");
  await expect(chart.getByRole("img", { name: /historical closing prices/ })).toHaveAttribute("aria-label", /TCS historical closing prices/);
  await expect(chart).toContainText("₹210.00");
  await page.route("**/api/v1/stocks/*/prices?**", route => route.fulfill({ status: 503, json: { detail: "Explicit provider failure" } }));
  await chart.getByRole("button", { name: "1Y", exact: true }).click();
  await expect(chart.getByText("Price history unavailable", { exact: true })).toBeVisible();
  await expect(chart.getByRole("img", { name: /historical closing prices/ })).toHaveCount(0);
  await expect(chart).not.toContainText("₹210.00");
});

test("global search supports shortcut, arrow selection, escape and clearing", async ({
  page,
}) => {
  await page.goto("/");
  const input = page.getByRole("combobox", { name: "Global stock search" });
  await page.keyboard.press("Control+k");
  await expect(input).toBeFocused();
  await input.fill("TCS");
  await expect(page.getByRole("listbox").getByRole("option")).toContainText("TCS");
  await input.press("ArrowDown");
  await expect(page.getByRole("listbox").getByRole("option")).toHaveAttribute(
    "aria-selected",
    "true",
  );
  await input.press("Escape");
  await expect(page.getByRole("listbox")).toBeHidden();
  await input.press("ArrowDown");
  await input.press("Enter");
  await expect(page).toHaveURL(/\/stocks\/TCS$/);
  await input.fill("TCS");
  await page.getByRole("button", { name: "Clear global stock search" }).click();
  await expect(input).toHaveValue("");
  await expect(input).toBeFocused();
});

test("search failures, empty and malformed responses stay distinct and retry works", async ({
  page,
}) => {
  let status: "error" | "invalid" | "empty" | "success" = "error";
  await page.route("**/stocks/search?*", (route) =>
    route.fulfill(
      status === "error"
        ? { status: 503, json: {} }
        : {
            json:
              status === "invalid"
                ? [{ symbol: "BROKEN" }]
                : status === "empty"
                  ? []
                  : [stock],
          },
    ),
  );
  await page.goto("/");
  const input = page.getByRole("combobox", { name: "Global stock search" });
  await input.fill("TCS");
  await expect(
    page.getByRole("alert").filter({ hasText: "Retry search" }),
  ).toContainText("unavailable");
  status = "invalid";
  await page.getByRole("button", { name: "Retry search" }).click();
  await expect(
    page.getByRole("alert").filter({ hasText: "Retry search" }),
  ).toContainText("incomplete search results");
  status = "empty";
  await page.getByRole("button", { name: "Retry search" }).click();
  await expect(page.getByText("No matches for")).toBeVisible();
  status = "success";
  await input.fill("TCS ");
  await expect(page.getByRole("listbox").getByRole("option")).toContainText("TCS");
});

test("a delayed earlier search cannot replace newer results", async ({
  page,
}) => {
  let started = false;
  await page.route("**/stocks/search?*", async (route) => {
    const q = new URL(route.request().url()).searchParams.get("q");
    if (q === "old") {
      started = true;
      await new Promise((resolve) => setTimeout(resolve, 800));
    }
    await route
      .fulfill({ json: [{ ...stock, symbol: q === "old" ? "OLD" : "NEW" }] })
      .catch(() => {});
  });
  await page.goto("/");
  const input = page.getByRole("combobox", { name: "Global stock search" });
  await input.fill("old");
  await expect.poll(() => started).toBe(true);
  await input.fill("new");
  await expect(page.getByRole("listbox").getByRole("option")).toContainText("NEW");
  await page.waitForTimeout(900);
  await expect(page.getByRole("listbox").getByRole("option")).not.toContainText("OLD");
});

test("indices and news recover from provider failure without endless loading", async ({
  page,
}) => {
  await page.addInitScript(() => { document.cookie = "smartstock_test_session=1;path=/;SameSite=Strict"; });
  let healthy = false;
  await page.route("**/stocks/indices", (route) =>
    route.fulfill(healthy ? { json: [index] } : { status: 503, json: {} }),
  );
  await page.route("**/api/v1/documents/news", (route) =>
    route.fulfill(healthy ? { json: [] } : { status: 503, json: {} }),
  );
  await page.goto("/");
  await expect(page.getByText("Market indices unavailable")).toBeVisible();
  await expect(
    page.getByText("News unavailable", { exact: true }),
  ).toBeVisible();
  healthy = true;
  await page.getByRole("button", { name: "Try again" }).first().click();
  await expect(
    page.getByRole("region", { name: "Market indices" }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Refresh News" }).click();
  await expect(
    page.getByText("No news articles found for this category."),
  ).toBeVisible();
});

test("directory survives quote failures and explains directory failure", async ({
  page,
}) => {
  await page.route("**/api/v1/market/events?**", (route) =>
    route.fulfill({ status: 503, json: {} }),
  );
  await page.route("**/api/v1/market/changes?**", route => route.fulfill({ status: 503, json: {} }));
  await page.goto("/stocks");
  await expect(
    page.getByRole("status").filter({ hasText: "Reconnecting" }),
  ).toBeVisible();
  await page.getByLabel("Filter directory", { exact: true }).fill("TCS");
  await expect(
    page.getByRole("link", { name: /Tata Consultancy/ }),
  ).toBeVisible();
  const emptyCachePage = await page.context().browser()!.newPage();
  await emptyCachePage.route("**/market/catalog?**", (route) =>
    route.fulfill({ status: 503, json: {} }),
  );
  await emptyCachePage.goto(new URL("/stocks", page.url()).toString());
  await expect(emptyCachePage.getByText("Stock directory unavailable")).toBeVisible();
  await emptyCachePage.close();
});

for (const width of [390, 768, 1440]) {
  test(`navigation, theme persistence and accessible overview at ${width}px`, async ({
    page,
  }, testInfo) => {
    await page.setViewportSize({ width, height: 1000 });
    await page.goto("/");
    await expect(
      page.getByRole("region", { name: "Market indices" }),
    ).toBeVisible();
    if (width < 1024) {
      const openButton = page.getByRole("button", { name: "Open navigation" });
      await openButton.click();
      const dialog = page.getByRole("dialog", { name: "Navigation" });
      await expect(dialog).toBeVisible();
      await page.keyboard.press("Escape");
      await expect(dialog).toBeHidden();
      await expect(openButton).toBeFocused();
      await openButton.click();
      await dialog.getByRole("link", { name: "Markets", exact: true }).click();
      await expect(page).toHaveURL(/\/stocks$/);
      await expect(dialog).toBeHidden();
      await page.goto("/");
    }
    for (const theme of ["light", "dark"]) {
      const root = page.locator("html");
      if (!(await root.getAttribute("class"))?.split(" ").includes(theme))
        await page.getByRole("button", { name: "Toggle Theme" }).click();
      await expect(root).toHaveClass(new RegExp(theme));
      await page.reload();
      await expect(root).toHaveClass(new RegExp(theme));
      await expect(
        page.getByRole("region", { name: "Market indices" }),
      ).toBeVisible();
      expect(
        await page.evaluate(
          () => document.documentElement.scrollWidth <= innerWidth,
        ),
      ).toBe(true);
      // Axe evaluation crashes Firefox 159 on Windows in both partial and
      // legacy modes. Chromium runs the full ruleset; Firefox still exercises
      // every interaction, theme, viewport and screenshot assertion above.
      if (testInfo.project.name === "chromium") {
        const result = await new AxeBuilder({ page })
          .withTags(["wcag2a", "wcag2aa", "wcag21aa"])
          .analyze();
        expect(result.violations.map(item => ({ id: item.id, nodes: item.nodes.map(node => node.target) }))).toEqual([]);
      }
      await page.screenshot({
        path: testInfo.outputPath(`overview-${theme}-${width}.png`),
        fullPage: true,
      });
    }
  });
}

test("account controls enforce admin visibility and preserve protected entry", async ({
  page,
}) => {
  await page.addInitScript((value) => {
    document.cookie = "smartstock_test_session=1;path=/;SameSite=Strict";
    localStorage.setItem("smartstock_user", JSON.stringify(value));
  }, user);
  await page.goto("/");
  await expect(page.getByRole("link", { name: "Administration" })).toBeHidden();
  await page.getByRole("button", { name: "Account navigation" }).click();
  await expect(page.getByText(user.email)).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(
    page.getByRole("button", { name: "Account navigation" }),
  ).toBeFocused();
  for (const path of ["/portfolio", "/wallet", "/backtesting", "/profile"]) {
    await page.goto(path);
    await expect(page).toHaveURL(new RegExp(`${path}$`));
    await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
  }
  await page.getByRole("button", { name: "Account navigation" }).click();
  await page.getByRole("button", { name: "Log out", exact: true }).click();
  await expect(page).toHaveURL(/\/login(?:\?|$)/);
});

for (const width of [390, 768]) {
  test(`existing research and account pages fit ${width}px`, async ({ page }, testInfo) => {
    test.setTimeout(60000);
    await page.setViewportSize({ width, height: 1000 });
    const errors: string[] = [];
    page.on("pageerror", error => errors.push(error.message));
    await page.addInitScript(value => {
      document.cookie = "smartstock_test_session=1;path=/;SameSite=Strict";
      localStorage.setItem("smartstock_user", JSON.stringify(value));
    }, user);
    for (const route of ["/stocks", "/stocks/TCS", "/compare", "/portfolio", "/wallet", "/backtesting", "/profile"]) {
      await page.goto(route);
      await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), route).toBe(true);
      if (route === "/stocks/TCS") {
        await page.getByRole("button", { name: "Virtual Buy", exact: true }).click();
        const dialog = page.getByRole("dialog", { name: "Virtual buy order for TCS" });
        await expect(dialog).toBeVisible();
        await page.keyboard.press("Escape");
        await expect(dialog).toBeHidden();
        await expect(page.getByRole("button", { name: "Virtual Buy", exact: true })).toBeFocused();
      }
      await page.screenshot({ path: testInfo.outputPath(`route-${route.replaceAll("/", "-")}-${width}.png`), fullPage: true });
    }
    expect(errors).toEqual([]);
  });
}

test("research and portfolio show unavailable states rather than fabricated metrics", async ({ page }) => {
  await page.goto("/stocks/TCS");
  await expect(page.getByRole("heading", { name: "TCS", exact: true })).toBeVisible();
  await expect(page.getByText("54.20 (NEUTRAL)", { exact: true })).toBeHidden();
  await expect(page.getByText("BULLISH (+1.45)", { exact: true })).toBeHidden();
  await expect(page.getByText("Price history unavailable", { exact: true })).toBeVisible();
  await expect(page.getByText("DELAYED (15M)", { exact: false })).toBeHidden();
  await page.addInitScript(value => {
    document.cookie = "smartstock_test_session=1;path=/;SameSite=Strict";
    localStorage.setItem("smartstock_user", JSON.stringify(value));
  }, user);
  await page.route("**/api/v1/portfolio", route => route.fulfill({ status: 503, json: {} }));
  await page.goto("/portfolio");
  await expect(page.getByText("Portfolio unavailable", { exact: true })).toBeVisible();
  await expect(page.getByText("Portfolio Net Worth", { exact: true })).toBeHidden();
});

test("research indicators disclose warmup and reject misaligned snapshots", async ({ page }, testInfo) => {
  const timestamp = "2026-12-03T09:15:00+05:30";
  await page.route("**/api/v1/stocks/TCS/prices?*", route => route.fulfill({ json: [
    { timestamp, time_label: "Fixture session", open: 100, high: 102, low: 98, close: 100, volume: 10 },
  ] }));
  let aligned = true;
  await page.route("**/api/v1/stocks/TCS/indicators?*", route => route.fulfill({ json: {
    timestamps: [aligned ? timestamp : "2026-12-02T09:15:00+05:30"],
    indicators: { latest: { atr14: 4, bollinger_lower: 90, bollinger_upper: 110, session_vwap: null },
      methodology: { atr: "Wilder smoothing; 14 bars", bollinger: "20 bars; population standard deviation", vwap: "Unavailable: daily bars cannot establish session VWAP" } },
  } }));
  await page.goto("/stocks/TCS");
  const metrics = page.getByRole("definition");
  await expect(metrics.filter({ hasText: "₹4.00" })).toBeVisible();
  await expect(page.getByText("₹90.00 / ₹110.00", { exact: true })).toBeVisible();
  await page.getByText("Indicator methodology", { exact: true }).click();
  await expect(page.getByText(/daily bars cannot establish session VWAP/)).toBeVisible();
  for (const width of [390, 768, 1440]) {
    await page.setViewportSize({ width, height: 1000 });
    for (const theme of ["light", "dark"]) {
      if (!(await page.locator("html").getAttribute("class"))?.split(" ").includes(theme))
        await page.getByRole("button", { name: "Toggle Theme" }).click();
      await expect(page.locator("html")).toHaveClass(new RegExp(theme));
      await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
      await page.screenshot({ path: testInfo.outputPath(`research-${theme}-${width}.png`), fullPage: true });
    }
  }
  aligned = false;
  await page.getByRole("button", { name: "1W", exact: true }).click();
  await expect(page.getByText("₹90.00 / ₹110.00", { exact: true })).toBeHidden();
  await expect(page.getByText("Unavailable / Unavailable", { exact: true })).toBeVisible();
});

test("research accepts a valid price without previous close and retries provider failure", async ({ page }) => {
  let available = false;
  await page.route("**/api/v1/stocks/TCS", route => available
    ? route.fulfill({ json: { ...stock, quote: { ...stock, change: null, change_percent: null } } })
    : route.fulfill({ status: 503, json: { detail: "Explicit fixture outage" } }));
  const errors: string[] = [];
  page.on("pageerror", error => errors.push(error.message));
  await page.goto("/stocks/TCS");
  await expect(page.getByText("Stock data unavailable", { exact: true })).toBeVisible();
  available = true;
  await page.getByRole("button", { name: "Try again", exact: true }).click();
  await expect(page.getByRole("heading", { name: "TCS", exact: true })).toBeVisible();
  await expect(page.getByText("Session change unavailable", { exact: true })).toBeVisible();
  expect(errors).toEqual([]);
});

test("wallet failure and holdings failure never become invented balances or empty holdings", async ({ page }) => {
  await page.addInitScript(value => {
    document.cookie = "smartstock_test_session=1;path=/;SameSite=Strict";
    localStorage.setItem("smartstock_user", JSON.stringify(value));
  }, user);
  await page.route("**/api/v1/wallet/balance", route => route.fulfill({ status: 503, json: { detail: "Explicit fixture failure" } }));
  await page.goto("/wallet");
  await expect(page.getByText("Wallet unavailable", { exact: true })).toBeVisible();
  await expect(page.getByText("Available Demo Cash", { exact: true })).toBeHidden();
  await page.route("**/api/v1/portfolio/holdings", route => route.fulfill({ status: 503, json: {} }));
  await page.goto("/portfolio");
  await expect(page.getByText("Portfolio unavailable", { exact: true })).toBeVisible();
  await expect(page.getByText(/You do not have any active stock holdings/)).toBeHidden();
});

test("an ambiguous order retry keeps its idempotency key", async ({ page }) => {
  await page.addInitScript(value => {
    document.cookie = "smartstock_test_session=1;path=/;SameSite=Strict";
    localStorage.setItem("smartstock_user", JSON.stringify(value));
  }, user);
  const keys: string[] = [];
  await page.route("**/api/v1/orders/buy", async route => {
    keys.push(route.request().headers()["idempotency-key"]);
    if (keys.length === 1) await route.abort("failed");
    else await route.fulfill({ status: 201, json: { id: "explicit-fixture-order" } });
  });
  await page.goto("/stocks/TCS");
  await page.getByRole("button", { name: "Virtual Buy", exact: true }).click();
  const dialog = page.getByRole("dialog", { name: "Virtual buy order for TCS" });
  await dialog.getByRole("button", { name: "Confirm Virtual BUY" }).click();
  await expect(dialog.getByRole("alert")).toBeVisible();
  await dialog.getByRole("button", { name: "Confirm Virtual BUY" }).click();
  await expect(dialog).toBeHidden();
  expect(keys).toHaveLength(2);
  expect(keys[0]).toBeTruthy();
  expect(keys[1]).toBe(keys[0]);
});

test("backtesting requires an explicit opt-in for unverified price adjustment", async ({ page }, testInfo) => {
  await page.addInitScript(value => {
    document.cookie = "smartstock_test_session=1;path=/;SameSite=Strict";
    localStorage.setItem("smartstock_user", JSON.stringify(value));
  }, user);
  const requests: boolean[] = [];
  await page.route("**/api/v1/backtesting/run", route => {
    requests.push(route.request().postDataJSON().allow_unverified_adjustment);
    return route.fulfill({ status: 422, json: { detail: "Explicit fixture: corporate-action adjustment is unverified" } });
  });
  await page.goto("/backtesting");
  await page.getByPlaceholder(/Search TCS/).fill("TCS");
  await page.getByRole("button").filter({ hasText: "Tata Consultancy Services (test fixture)" }).click();
  const optIn = page.getByRole("checkbox", { name: /Allow unverified corporate-action adjustment/ });
  await expect(optIn).not.toBeChecked();
  await page.getByRole("button", { name: /Run Backtest/i }).click();
  await expect(page.getByRole("main").getByRole("alert")).toContainText("adjustment is unverified");
  await optIn.check();
  await page.getByRole("button", { name: /Run Backtest/i }).click();
  await expect.poll(() => requests.length).toBe(2);
  expect(requests).toEqual([false, true]);
  for (const width of [390, 768, 1440]) {
    await page.setViewportSize({ width, height: 1000 });
    for (const theme of ["light", "dark"]) {
      if (!(await page.locator("html").getAttribute("class"))?.split(" ").includes(theme))
        await page.getByRole("button", { name: "Toggle Theme" }).click();
      await expect(page.locator("html")).toHaveClass(new RegExp(theme));
      await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
      await page.screenshot({ path: testInfo.outputPath(`lab-${theme}-${width}.png`), fullPage: true });
    }
  }
});
