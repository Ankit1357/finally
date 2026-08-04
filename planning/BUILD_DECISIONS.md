# FinAlly Build — Shared Decisions & Contract

This document resolves the open questions in `PLAN.md` §13 and defines the concrete
contracts every team member builds against. **When PLAN.md and this file disagree, this
file wins.** The market-data subsystem (`backend/app/market/`) is already complete — see
`MARKET_DATA_SUMMARY.md`. Do not modify it unless a defect is found; coordinate first.

## Resolved decisions (PLAN.md §13)

1. **Tracked ticker set = union(watchlist, open positions).** The backend keeps the market
   data source subscribed to every watched ticker *and* every ticker with an open position,
   so valuation/P&L always has a live price.
2. **Removing a watched ticker with an open position is allowed** — the ticker stays priced
   (still in the tracked set) because the position keeps it there. The watchlist row is
   removed; pricing continues.
3. **Unknown tickers are accepted.** In simulator mode, an unseeded ticker gets a synthesized
   seed price (random, plausible range ~$20–$500) and default GBM params. Add-ticker never
   fails for an unknown-but-valid symbol.
4. **Ticker validation:** uppercase A–Z, 1–5 chars, letters only (`^[A-Z]{1,5}$`). Lowercase
   input is upper-cased before validation. Invalid format → `400` with
   `{"detail": "Invalid ticker"}`.
5. **Market-closed / stale data (Massive mode):** last-known price is acceptable. No staleness
   UI. (Simulator runs 24/7 anyway.)
6. **SSE contract (matches the already-implemented, tested `create_stream_router` — do NOT
   change the market subsystem):** the endpoint emits an event whenever the price cache
   version changes (polled every ~500ms; with the simulator this is effectively continuous).
   Each event's `data:` line is a JSON **object mapping ticker → `PriceUpdate.to_dict()`**,
   i.e. `data: {"AAPL": {"ticker":"AAPL","price":190.5,...}, "GOOGL": {...}}` — NOT a single
   update. A `retry: 1000` directive is sent first so EventSource auto-reconnects after ~1s.
   There is no separate heartbeat comment; the frequent version-change emits keep the
   connection warm. Frontend consumes the map; tests assert the map shape.
7. **Trades are quantity-only** (fractional `REAL` allowed). No dollar-denominated orders in
   the REST API. The LLM may compute a share quantity itself from a dollar amount.
8. **Selling the full position deletes the `positions` row** (quantity reaches ~0 → row gone).
9. **Conversation history budget:** load the last **20** `chat_messages` rows (10 turns) into
   the LLM prompt, oldest-first.
10. **Structured output:** use the `cerebras` skill (LiteLLM → OpenRouter,
    `openrouter/openai/gpt-oss-120b`, Cerebras provider) with a JSON schema. If the provider
    rejects strict structured output, fall back to JSON mode + Pydantic validation/repair.
11. **DB init:** FastAPI **lifespan** startup event (not first-request). Create tables + seed
    if empty, then start the market data source subscribed to the seeded watchlist.
12. **Persistence = bind mount `./db` → `/app/db`.** SQLite file at `/app/db/finally.db`.
    All of §4/§11 and the start scripts use the bind mount (NOT a named volume).
13. **`portfolio_snapshots` unbounded growth is acceptable** for the demo.
14. **`trades` table is the source of truth** for portfolio math. `chat_messages.actions` JSON
    is display-only (inline confirmations) — never used for valuation.

## Money / rounding rules

- Cash and prices are floats. Round money to cents only for **display** (frontend), not in the DB.
- Buy validation: `cash_balance >= quantity * price` (price = current cache price at fill).
- Sell validation: `position.quantity >= quantity`. Selling more than held → `400`.
- `avg_cost` on buy = weighted average. On sell, `avg_cost` is unchanged; quantity decreases.
- A trade at a ticker with no cached price → `400 {"detail": "No price for TICKER"}`.

## REST API contract (all JSON, same origin, prefix `/api`)

### `GET /api/health` → `200 {"status": "ok"}`

### `GET /api/portfolio`
```json
{
  "cash_balance": 8450.12,
  "total_value": 10234.55,
  "positions_value": 1784.43,
  "unrealized_pnl": 34.55,
  "positions": [
    {"ticker":"AAPL","quantity":5,"avg_cost":190.1,"current_price":195.2,
     "market_value":976.0,"unrealized_pnl":25.5,"unrealized_pnl_percent":2.68}
  ]
}
```

### `POST /api/portfolio/trade`  body `{"ticker":"AAPL","quantity":5,"side":"buy"}`
- `side` ∈ {`buy`,`sell`}. On success `200` returns the executed trade plus the updated
  portfolio snapshot:
```json
{"trade":{"id":"...","ticker":"AAPL","side":"buy","quantity":5,"price":195.2,
          "executed_at":"..."},
 "portfolio": { ...same shape as GET /api/portfolio... }}
```
- Validation failures → `400 {"detail":"..."}`.

### `GET /api/portfolio/history` → `{"snapshots":[{"total_value":10000.0,"recorded_at":"..."}]}`
(ascending by time)

### `GET /api/watchlist`
```json
{"watchlist":[{"ticker":"AAPL","price":195.2,"previous_price":194.9,
               "change":0.3,"change_percent":0.15,"direction":"up"}]}
```
Missing price fields may be `null` until the first tick arrives.

### `POST /api/watchlist` body `{"ticker":"PYPL"}` → `200 {"watchlist":[...]}` (full list). Adds to tracked set.
### `DELETE /api/watchlist/{ticker}` → `200 {"watchlist":[...]}`. Idempotent.

### `POST /api/chat` body `{"message":"buy 10 apple"}`
```json
{"message":"Bought 10 AAPL at $195.20.",
 "trades":[{"ticker":"AAPL","side":"buy","quantity":10,"price":195.2,"status":"executed"}],
 "watchlist_changes":[{"ticker":"PYPL","action":"add","status":"applied"}],
 "portfolio": { ...GET /api/portfolio shape... }}
```
- Failed actions carry `"status":"failed"` and an `"error"` string; the assistant message
  should explain the failure.

### `GET /api/stream/prices` — SSE, already implemented in `app/market/stream.py`.
Each `data:` line is a JSON object mapping ticker → `PriceUpdate.to_dict()` (see decision #6).

## Module ownership / layout

```
backend/app/
  market/            # DONE — do not modify without coordination
  db/                # Database Engineer: schema.sql, connection, models, repositories
  services/          # Backend: portfolio_service, watchlist_service (business logic)
  api/               # Backend: routers (portfolio, watchlist, chat, health)
  llm/               # LLM Engineer: client, prompts, schema, chat_service
  main.py            # Backend: FastAPI app, lifespan, static mount, router wiring
frontend/            # Frontend Engineer: Next.js static export (output: 'export')
scripts/             # DevOps: start_/stop_ mac + windows
test/                # Integration Tester: Playwright E2E + docker-compose.test.yml
Dockerfile,          # DevOps
docker-compose.yml   # DevOps
```

## Shared conventions

- Python: `uv`, ruff (line-length 100), pytest (asyncio_mode=auto). Tests in `backend/tests/`
  mirroring package layout. Keep the existing 73 market tests green.
- All DB access goes through the `db/` repositories — services and routers never write raw SQL.
- `user_id` is always `"default"` (single-user), but keep the column so multi-user is possible.
- `LLM_MOCK=true` → deterministic canned chat responses (no network). Integration tests rely on this.
- Timestamps are ISO-8601 UTC strings (`datetime.now(timezone.utc).isoformat()`).
- Frontend talks only to `/api/*` (same origin). No CORS config needed.
</content>
</invoke>
