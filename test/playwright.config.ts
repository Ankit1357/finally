import { defineConfig, devices } from "@playwright/test";

/**
 * Playwright config for FinAlly E2E tests.
 *
 * BASE_URL selects the target under test:
 *   - default http://localhost:8000 (the app container, single port, static + API)
 * The app is expected to already be running (container up via docker-compose.test.yml,
 * or a locally-started backend serving the static frontend export).
 */
const BASE_URL = process.env.BASE_URL ?? "http://localhost:8000";

export default defineConfig({
  testDir: "./e2e",
  // The suite mutates shared single-user state (cash, positions, watchlist),
  // so run serially within a file and use a single worker across files.
  fullyParallel: false,
  workers: 1,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 1 : 0,
  timeout: 30_000,
  expect: { timeout: 10_000 },
  reporter: [["list"], ["html", { open: "never" }]],
  use: {
    baseURL: BASE_URL,
    trace: "on-first-retry",
    screenshot: "only-on-failure",
    video: "retain-on-failure",
  },
  projects: [
    {
      name: "chromium",
      use: { ...devices["Desktop Chrome"] },
    },
  ],
});
