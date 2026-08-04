# FinAlly E2E Tests

Playwright end-to-end suite covering the PLAN.md §12 scenarios against the full
app container (FastAPI + static Next.js export) with `LLM_MOCK=true`.

## Layout

- `e2e/api-contract.spec.ts` — REST contract (portfolio, watchlist, trade, chat, history). No UI needed.
- `e2e/sse-stream.spec.ts` — SSE payload shape, live price movement, reconnect resilience.
- `e2e/ui-flows.spec.ts` — Browser flows: fresh start, watchlist add/remove, buy/sell, portfolio viz, AI chat.
- `e2e/helpers.ts` — Shared helpers **and the `data-testid` selector contract** the UI tests rely on.

## Running

### Against the containerized stack (primary, CI path)

From the repo root:

```bash
docker compose -f test/docker-compose.test.yml up --build \
  --abort-on-container-exit --exit-code-from playwright
```

The `playwright` service exit code is the suite result (0 = all green). The app
runs with `LLM_MOCK=true` and the simulator market source; the DB is ephemeral so
every run starts from a freshly seeded baseline ($10,000 cash, 10 default tickers).

### Against a locally running app (dev loop)

Start the app on `http://localhost:8000` (backend serving the static export), then:

```bash
cd test
npm install
npx playwright install --with-deps chromium
npx playwright test                       # all
npx playwright test e2e/api-contract.spec.ts   # one file
BASE_URL=http://localhost:8000 npx playwright test
```

## Selector contract

The UI specs locate elements by `data-testid`. The full list of required testids
is documented at the top of `e2e/helpers.ts`. Frontend changes that rename or drop
these will break the UI suite — keep them stable or update the contract there.

## Notes

- The suite runs serially with a single worker because it mutates shared
  single-user state (cash, positions, watchlist).
- The SSE `data:` payload is a **map keyed by ticker**, not a single update
  (matches `app/market/stream.py`).
