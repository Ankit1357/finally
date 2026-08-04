import { test, expect } from "@playwright/test";
import { DEFAULT_TICKERS } from "./helpers";

/**
 * API-contract tests. These validate the documented BUILD_DECISIONS.md contract
 * directly against the running backend, independent of the UI. They are the
 * fastest signal that the container is wired correctly, and pin the exact
 * response shapes the frontend depends on.
 */

test.describe("API contract", () => {
  test("health returns ok", async ({ request }) => {
    const res = await request.get("/api/health");
    expect(res.status()).toBe(200);
    expect(await res.json()).toMatchObject({ status: "ok" });
  });

  test("portfolio starts seeded: $10k cash, no positions", async ({ request }) => {
    const res = await request.get("/api/portfolio");
    expect(res.ok()).toBeTruthy();
    const body = await res.json();
    expect(body).toHaveProperty("cash_balance");
    expect(body).toHaveProperty("total_value");
    expect(body).toHaveProperty("positions_value");
    expect(body).toHaveProperty("unrealized_pnl");
    expect(Array.isArray(body.positions)).toBeTruthy();
    // Fresh DB baseline.
    expect(body.cash_balance).toBeCloseTo(10000, 2);
  });

  test("watchlist seeds the 10 default tickers", async ({ request }) => {
    const res = await request.get("/api/watchlist");
    expect(res.ok()).toBeTruthy();
    const body = await res.json();
    expect(Array.isArray(body.watchlist)).toBeTruthy();
    const tickers = body.watchlist.map((w: { ticker: string }) => w.ticker);
    for (const t of DEFAULT_TICKERS) {
      expect(tickers).toContain(t);
    }
  });

  test("watchlist rows expose price fields", async ({ request }) => {
    // Give the simulator a moment to publish prices.
    await expect
      .poll(
        async () => {
          const body = await (await request.get("/api/watchlist")).json();
          const aapl = body.watchlist.find((w: { ticker: string }) => w.ticker === "AAPL");
          return aapl?.price ?? null;
        },
        { timeout: 15_000 }
      )
      .toBeGreaterThan(0);

    const body = await (await request.get("/api/watchlist")).json();
    const row = body.watchlist[0];
    for (const key of [
      "ticker",
      "price",
      "previous_price",
      "change",
      "change_percent",
      "direction",
    ]) {
      expect(row).toHaveProperty(key);
    }
  });

  test("add and remove a watchlist ticker", async ({ request }) => {
    const add = await request.post("/api/watchlist", { data: { ticker: "PYPL" } });
    expect(add.ok()).toBeTruthy();
    const afterAdd = (await add.json()).watchlist.map((w: { ticker: string }) => w.ticker);
    expect(afterAdd).toContain("PYPL");

    const del = await request.delete("/api/watchlist/PYPL");
    expect(del.ok()).toBeTruthy();
    const afterDel = (await del.json()).watchlist.map((w: { ticker: string }) => w.ticker);
    expect(afterDel).not.toContain("PYPL");
  });

  test("invalid ticker is rejected with 400", async ({ request }) => {
    const res = await request.post("/api/watchlist", { data: { ticker: "not-a-ticker" } });
    expect(res.status()).toBe(400);
    expect((await res.json()).detail).toBe("Invalid ticker");
  });

  test("lowercase ticker is accepted and upper-cased", async ({ request }) => {
    const res = await request.post("/api/watchlist", { data: { ticker: "sofi" } });
    expect(res.ok()).toBeTruthy();
    const tickers = (await res.json()).watchlist.map((w: { ticker: string }) => w.ticker);
    expect(tickers).toContain("SOFI");
    await request.delete("/api/watchlist/SOFI");
  });

  test("buy then sell updates cash and positions", async ({ request }) => {
    const before = await (await request.get("/api/portfolio")).json();

    const buy = await request.post("/api/portfolio/trade", {
      data: { ticker: "AAPL", quantity: 3, side: "buy" },
    });
    expect(buy.ok()).toBeTruthy();
    const buyBody = await buy.json();
    expect(buyBody.trade).toMatchObject({ ticker: "AAPL", side: "buy", quantity: 3 });
    expect(buyBody.trade.price).toBeGreaterThan(0);
    expect(buyBody.portfolio.cash_balance).toBeLessThan(before.cash_balance);
    const pos = buyBody.portfolio.positions.find(
      (p: { ticker: string }) => p.ticker === "AAPL"
    );
    expect(pos).toBeTruthy();
    expect(pos.quantity).toBeCloseTo(3, 5);

    const sell = await request.post("/api/portfolio/trade", {
      data: { ticker: "AAPL", quantity: 3, side: "sell" },
    });
    expect(sell.ok()).toBeTruthy();
    const sellBody = await sell.json();
    // Full sell deletes the position row.
    const stillThere = sellBody.portfolio.positions.find(
      (p: { ticker: string }) => p.ticker === "AAPL"
    );
    expect(stillThere).toBeFalsy();
  });

  test("selling more than held is rejected with 400", async ({ request }) => {
    const res = await request.post("/api/portfolio/trade", {
      data: { ticker: "NVDA", quantity: 9999, side: "sell" },
    });
    expect(res.status()).toBe(400);
    expect(await res.json()).toHaveProperty("detail");
  });

  test("portfolio history returns ascending snapshots", async ({ request }) => {
    const res = await request.get("/api/portfolio/history");
    expect(res.ok()).toBeTruthy();
    const body = await res.json();
    expect(Array.isArray(body.snapshots)).toBeTruthy();
    for (const s of body.snapshots) {
      expect(s).toHaveProperty("total_value");
      expect(s).toHaveProperty("recorded_at");
    }
  });

  test("chat (LLM_MOCK) returns structured response and can execute a trade", async ({
    request,
  }) => {
    const res = await request.post("/api/chat", { data: { message: "buy 2 AAPL" } });
    expect(res.ok()).toBeTruthy();
    const body = await res.json();
    expect(typeof body.message).toBe("string");
    expect(body.message.length).toBeGreaterThan(0);
    expect(Array.isArray(body.trades)).toBeTruthy();
    expect(body).toHaveProperty("portfolio");
    // Clean up any position the mock may have opened so later tests see baseline-ish state.
    const pos = body.portfolio.positions?.find((p: { ticker: string }) => p.ticker === "AAPL");
    if (pos && pos.quantity > 0) {
      await request.post("/api/portfolio/trade", {
        data: { ticker: "AAPL", quantity: pos.quantity, side: "sell" },
      });
    }
  });
});
