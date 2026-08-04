import { test, expect } from "@playwright/test";
import {
  DEFAULT_TICKERS,
  getCashBalance,
  getPortfolioTotal,
  parseMoney,
  waitForPrices,
} from "./helpers";

/**
 * UI-driven E2E flows covering PLAN.md §12 scenarios. These drive the real
 * frontend via the selector contract documented in helpers.ts. They exercise
 * the full stack: browser -> /api/* -> services -> DB, and the SSE-driven
 * live UI.
 */

test.beforeEach(async ({ page }) => {
  await page.goto("/");
});

test.describe("Fresh start", () => {
  test("default watchlist, $10k balance, and streaming prices are visible", async ({ page }) => {
    // Default 10-ticker watchlist visible.
    const rows = page.getByTestId("watchlist-row");
    await expect(rows).toHaveCount(DEFAULT_TICKERS.length);
    for (const t of DEFAULT_TICKERS) {
      await expect(page.locator(`[data-testid="watchlist-row"][data-ticker="${t}"]`)).toBeVisible();
    }

    // $10,000 balance shown.
    expect(await getCashBalance(page)).toBeCloseTo(10000, 2);

    // Prices stream: the first row's price is populated and updates over time.
    await waitForPrices(page);
    const priceEl = rows.first().getByTestId("watchlist-price");
    const first = parseMoney(await priceEl.textContent());
    await expect
      .poll(async () => parseMoney(await priceEl.textContent()), { timeout: 15_000 })
      .not.toBe(first);
  });

  test("connection status indicator shows connected", async ({ page }) => {
    const dot = page.getByTestId("connection-status");
    await expect(dot).toHaveAttribute("data-status", "connected", { timeout: 15_000 });
  });
});

test.describe("Watchlist management", () => {
  test("add and remove a ticker", async ({ page }) => {
    await page.getByTestId("add-ticker-input").fill("PYPL");
    await page.getByTestId("add-ticker-submit").click();

    const pyplRow = page.locator('[data-testid="watchlist-row"][data-ticker="PYPL"]');
    await expect(pyplRow).toBeVisible();

    await pyplRow.getByTestId("remove-ticker").click();
    await expect(pyplRow).toHaveCount(0);
  });
});

test.describe("Trading", () => {
  test("buy shares: cash decreases and a position appears", async ({ page }) => {
    await waitForPrices(page);
    const cashBefore = await getCashBalance(page);

    await page.getByTestId("trade-ticker").fill("AAPL");
    await page.getByTestId("trade-quantity").fill("2");
    await page.getByTestId("trade-buy").click();

    const posRow = page.locator('[data-testid="position-row"][data-ticker="AAPL"]');
    await expect(posRow).toBeVisible();

    await expect
      .poll(async () => getCashBalance(page), { timeout: 10_000 })
      .toBeLessThan(cashBefore);
  });

  test("sell shares: cash increases and the position disappears", async ({ page }) => {
    await waitForPrices(page);

    // Ensure we hold something to sell.
    await page.getByTestId("trade-ticker").fill("MSFT");
    await page.getByTestId("trade-quantity").fill("1");
    await page.getByTestId("trade-buy").click();
    await expect(
      page.locator('[data-testid="position-row"][data-ticker="MSFT"]')
    ).toBeVisible();

    const cashBefore = await getCashBalance(page);

    await page.getByTestId("trade-ticker").fill("MSFT");
    await page.getByTestId("trade-quantity").fill("1");
    await page.getByTestId("trade-sell").click();

    // Full sell removes the row.
    await expect(
      page.locator('[data-testid="position-row"][data-ticker="MSFT"]')
    ).toHaveCount(0);
    await expect
      .poll(async () => getCashBalance(page), { timeout: 10_000 })
      .toBeGreaterThan(cashBefore);
  });
});

test.describe("Portfolio visualization", () => {
  test("heatmap renders and P&L chart has data after a trade", async ({ page }) => {
    await waitForPrices(page);

    await page.getByTestId("trade-ticker").fill("NVDA");
    await page.getByTestId("trade-quantity").fill("1");
    await page.getByTestId("trade-buy").click();
    await expect(
      page.locator('[data-testid="position-row"][data-ticker="NVDA"]')
    ).toBeVisible();

    // Heatmap renders a rectangle/cell for the position.
    const heatmap = page.getByTestId("portfolio-heatmap");
    await expect(heatmap).toBeVisible();
    // Treemap should draw at least one svg/canvas child once a position exists.
    await expect
      .poll(async () => heatmap.locator("svg, canvas, rect, [data-cell]").count(), {
        timeout: 10_000,
      })
      .toBeGreaterThan(0);

    // P&L chart present with drawn data.
    const pnl = page.getByTestId("pnl-chart");
    await expect(pnl).toBeVisible();
    await expect
      .poll(async () => pnl.locator("svg, canvas, path").count(), { timeout: 10_000 })
      .toBeGreaterThan(0);

    // Header total is populated.
    expect(await getPortfolioTotal(page)).toBeGreaterThan(0);
  });
});

test.describe("AI chat (LLM_MOCK)", () => {
  test("send a message, receive a response, and see inline trade execution", async ({ page }) => {
    await waitForPrices(page);

    await page.getByTestId("chat-input").fill("buy 2 shares of AAPL");
    await page.getByTestId("chat-send").click();

    // Assistant reply appears.
    const assistantMsg = page
      .locator('[data-testid="chat-message"][data-role="assistant"]')
      .last();
    await expect(assistantMsg).toBeVisible({ timeout: 15_000 });
    await expect(assistantMsg).not.toHaveText("");

    // Inline trade confirmation chip appears.
    await expect(page.getByTestId("chat-action").first()).toBeVisible({ timeout: 15_000 });

    // The executed trade is reflected in the positions table.
    await expect(
      page.locator('[data-testid="position-row"][data-ticker="AAPL"]')
    ).toBeVisible({ timeout: 15_000 });
  });
});
