import { defineConfig, devices } from "@playwright/test";
import path from "node:path";

const testPython =
  process.env.SMARTSTOCK_TEST_PYTHON ||
  (process.platform === "win32"
    ? path.resolve(__dirname, "../backend/.venv/Scripts/python.exe")
    : "python");
const webPort = Number(process.env.SMARTSTOCK_E2E_WEB_PORT || "3100");
const apiPort = Number(process.env.SMARTSTOCK_E2E_API_PORT || "8011");

export default defineConfig({
  testDir: "./e2e",
  fullyParallel: true,
  workers: 2,
  retries: process.env.CI ? 1 : 0,
  reporter: "list",
  use: {
    baseURL: `http://127.0.0.1:${webPort}`,
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
  },
  projects: [
    {
      name: "chromium",
      use: {
        ...devices["Desktop Chrome"],
        viewport: { width: 1440, height: 1000 },
      },
    },
    {
      name: "firefox",
      use: {
        ...devices["Desktop Firefox"],
        viewport: { width: 1440, height: 1000 },
      },
    },
  ],
  webServer: [
    {
      command: `node node_modules/next/dist/bin/next start -p ${webPort} --hostname 127.0.0.1`,
      url: `http://127.0.0.1:${webPort}`,
      reuseExistingServer: false,
      timeout: 30000,
      env: { BACKEND_API_URL: `http://127.0.0.1:${apiPort}` },
    },
    {
      command: `"${testPython}" -m scripts.browser_test_server --port ${apiPort}`,
      cwd: path.resolve(__dirname, "../backend"),
      url: `http://127.0.0.1:${apiPort}/api/v1/health`,
      reuseExistingServer: false,
      timeout: 60000,
    },
  ],
});
