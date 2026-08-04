import { test, expect } from "@playwright/test";

/**
 * SSE contract + resilience tests.
 *
 * The stream (app/market/stream.py) emits `data:` lines that are a JSON MAP
 * keyed by ticker: {"AAPL": {ticker, price, previous_price, timestamp,
 * change, change_percent, direction}, ...}. It also emits a `retry: 1000`
 * directive so EventSource auto-reconnects.
 */

/** Read raw bytes from the SSE endpoint for a short window and return the text. */
async function readStreamFor(baseURL: string, ms: number): Promise<string> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), ms);
  let text = "";
  try {
    const resp = await fetch(`${baseURL}/api/stream/prices`, {
      headers: { Accept: "text/event-stream" },
      signal: controller.signal,
    });
    expect(resp.headers.get("content-type") ?? "").toContain("text/event-stream");
    const reader = resp.body!.getReader();
    const decoder = new TextDecoder();
    // Read until aborted.
    // eslint-disable-next-line no-constant-condition
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      text += decoder.decode(value, { stream: true });
    }
  } catch (err) {
    // Abort is expected when our window closes.
    if ((err as Error).name !== "AbortError") throw err;
  } finally {
    clearTimeout(timer);
  }
  return text;
}

test.describe("SSE stream", () => {
  test("emits retry directive and ticker-keyed price events", async ({ baseURL }) => {
    const text = await readStreamFor(baseURL!, 6000);
    expect(text).toContain("retry:");

    const dataLines = text
      .split("\n")
      .filter((l) => l.startsWith("data:"))
      .map((l) => l.slice("data:".length).trim());
    expect(dataLines.length).toBeGreaterThan(0);

    const parsed = JSON.parse(dataLines[dataLines.length - 1]);
    // Map keyed by ticker.
    expect(parsed).toHaveProperty("AAPL");
    const upd = parsed.AAPL;
    for (const k of [
      "ticker",
      "price",
      "previous_price",
      "timestamp",
      "change",
      "change_percent",
      "direction",
    ]) {
      expect(upd).toHaveProperty(k);
    }
    expect(upd.price).toBeGreaterThan(0);
  });

  test("prices change over time (simulator is live)", async ({ baseURL }) => {
    const text = await readStreamFor(baseURL!, 8000);
    const prices: number[] = [];
    for (const line of text.split("\n")) {
      if (!line.startsWith("data:")) continue;
      try {
        const obj = JSON.parse(line.slice("data:".length).trim());
        if (obj?.AAPL?.price != null) prices.push(obj.AAPL.price);
      } catch {
        /* partial line, skip */
      }
    }
    expect(prices.length).toBeGreaterThan(1);
    const distinct = new Set(prices.map((p) => p.toFixed(4)));
    expect(distinct.size).toBeGreaterThan(1);
  });

  test("connection recovers after a drop (reconnect)", async ({ baseURL }) => {
    // First connection, then abort it (simulates a drop).
    const first = await readStreamFor(baseURL!, 3000);
    expect(first).toContain("data:");

    // Reconnect: a brand-new EventSource-style GET must succeed and stream again.
    const second = await readStreamFor(baseURL!, 4000);
    const secondData = second.split("\n").filter((l) => l.startsWith("data:"));
    expect(secondData.length).toBeGreaterThan(0);
    const parsed = JSON.parse(secondData[secondData.length - 1].slice("data:".length).trim());
    expect(parsed).toHaveProperty("AAPL");
  });
});
