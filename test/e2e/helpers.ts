import { Page, expect, APIRequestContext } from "@playwright/test";

/**
 * Shared helpers + the selector/contract expectations the E2E suite relies on.
 *
 * SELECTOR CONTRACT (frontend-engineer): the UI tests locate elements by
 * `data-testid` first, falling back to visible text/role where reasonable.
 * Please expose these stable testids:
 *
 *   header:
 *     data-testid="cash-balance"        -> live cash balance text (e.g. "$10,000.00")
 *     data-testid="portfolio-total"     -> total portfolio value text
 *     data-testid="connection-status"   -> element whose data-status is
 *                                          "connected" | "reconnecting" | "disconnected"
 *   watchlist:
 *     data-testid="watchlist"           -> the watchlist container
 *     data-testid="watchlist-row"       -> one per ticker, with data-ticker="AAPL"
 *     within a row: data-testid="watchlist-price" (the live price text)
 *     data-testid="add-ticker-input"    -> text input to add a ticker
 *     data-testid="add-ticker-submit"   -> button to submit the add
 *     within a row: data-testid="remove-ticker" -> remove button
 *   trade bar:
 *     data-testid="trade-ticker"        -> ticker input
 *     data-testid="trade-quantity"      -> quantity input
 *     data-testid="trade-buy"           -> buy button
 *     data-testid="trade-sell"          -> sell button
 *   positions:
 *     data-testid="positions-table"     -> container
 *     data-testid="position-row"        -> one per position, data-ticker="AAPL"
 *   portfolio viz:
 *     data-testid="portfolio-heatmap"   -> treemap container (renders rects when positions exist)
 *     data-testid="pnl-chart"           -> P&L line chart container
 *   chat:
 *     data-testid="chat-input"          -> chat message textarea/input
 *     data-testid="chat-send"           -> send button
 *     data-testid="chat-messages"       -> scroll container
 *     data-testid="chat-message"        -> one per message, data-role="user"|"assistant"
 *     data-testid="chat-action"         -> inline trade/watchlist confirmation chip
 */

/** Parse a money string like "$10,000.00" or "10000" into a number. */
export function parseMoney(text: string | null): number {
  if (!text) return NaN;
  const cleaned = text.replace(/[^0-9.-]/g, "");
  return parseFloat(cleaned);
}

/** Read the current cash balance from the header. */
export async function getCashBalance(page: Page): Promise<number> {
  const el = page.getByTestId("cash-balance");
  await expect(el).toBeVisible();
  return parseMoney(await el.textContent());
}

/** Read the portfolio total value from the header. */
export async function getPortfolioTotal(page: Page): Promise<number> {
  const el = page.getByTestId("portfolio-total");
  await expect(el).toBeVisible();
  return parseMoney(await el.textContent());
}

/** Wait until the app has streamed at least one price for the default watchlist. */
export async function waitForPrices(page: Page): Promise<void> {
  const firstPrice = page
    .getByTestId("watchlist-row")
    .first()
    .getByTestId("watchlist-price");
  await expect(firstPrice).toBeVisible();
  await expect
    .poll(async () => parseMoney(await firstPrice.textContent()), { timeout: 15_000 })
    .toBeGreaterThan(0);
}

/** Reset shared single-user state to a clean seeded baseline via the API. */
export async function resetState(request: APIRequestContext): Promise<void> {
  // No dedicated reset endpoint in the contract; the compose stack starts from a
  // fresh ephemeral DB per run. This helper is a hook for a future reset route.
  // For now it is a no-op that verifies the API is reachable.
  const res = await request.get("/api/health");
  expect(res.ok()).toBeTruthy();
}

export const DEFAULT_TICKERS = [
  "AAPL",
  "GOOGL",
  "MSFT",
  "AMZN",
  "TSLA",
  "NVDA",
  "META",
  "JPM",
  "V",
  "NFLX",
];
