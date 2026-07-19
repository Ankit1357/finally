# FinAlly — AI Trading Workstation

A visually stunning, AI-powered trading workstation that streams live market data, simulates portfolio trading, and integrates an LLM chat assistant that can analyze positions and execute trades from natural language. It looks and feels like a modern Bloomberg terminal with an AI copilot.

Built entirely by coding agents as the capstone project for an agentic AI coding course.

## Features

- **Live price streaming** via Server-Sent Events, with green/red flash animations
- **Simulated portfolio** — $10k virtual cash, market orders, instant fills, no fees
- **Portfolio visualizations** — position heatmap (treemap), P&L chart, positions table
- **AI chat assistant** — analyzes holdings, suggests and auto-executes trades
- **Watchlist management** — track tickers manually or via the AI
- **Dark terminal aesthetic** — Bloomberg-inspired, data-dense layout

## Architecture

A single Docker container serves everything on port 8000:

- **Frontend** — Next.js (static export), TypeScript, Tailwind CSS
- **Backend** — FastAPI (Python / `uv`), SSE streaming
- **Database** — SQLite, initialized at startup, bind-mounted for persistence
- **AI** — LiteLLM → OpenRouter (`openai/gpt-oss-120b` via Cerebras) with structured outputs
- **Market data** — built-in GBM simulator (default) or Massive/Polygon.io API (optional)

## Quick Start

```bash
# Configure
cp .env.example .env      # add your OPENROUTER_API_KEY

# Build and run
docker build -t finally .
docker run -v "$(pwd)/db:/app/db" -p 8000:8000 --env-file .env finally

# Open http://localhost:8000
```

No login, no signup — the app opens straight into a seeded portfolio with 10 default tickers.

## Environment Variables

| Variable | Required | Description |
|---|---|---|
| `OPENROUTER_API_KEY` | Yes | OpenRouter API key for the AI chat assistant |
| `MASSIVE_API_KEY` | No | Massive (Polygon.io) key for real market data; omit to use the simulator |
| `LLM_MOCK` | No | Set `true` for deterministic mock LLM responses (testing) |

## Project Structure

```
finally/
├── frontend/    # Next.js static export
├── backend/     # FastAPI uv project (market data, portfolio, chat, SSE)
├── planning/    # Project documentation and agent contracts (see PLAN.md)
├── test/        # Playwright E2E tests
├── db/          # SQLite bind-mount target (runtime)
└── scripts/     # Start/stop helpers per OS
```

## Development

The backend is a `uv` project:

```bash
cd backend
uv sync --extra dev
uv run pytest              # run tests
uv run market_data_demo.py # live terminal price dashboard
```

See `backend/CLAUDE.md` for the market-data API and `planning/PLAN.md` for the full specification.

## Status

The market data subsystem (simulator, Massive client, price cache, SSE streaming) is complete — see `planning/MARKET_DATA_SUMMARY.md`. The remaining platform (portfolio, AI chat, frontend, Docker packaging) is under active development.

## License

See [LICENSE](LICENSE).
