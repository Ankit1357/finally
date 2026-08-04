-- FinAlly database schema (PLAN.md §7).
-- All tables carry a user_id defaulting to 'default' so multi-user is possible
-- without a migration. IDs are UUID strings; timestamps are ISO-8601 UTC strings.

CREATE TABLE IF NOT EXISTS users_profile (
    id           TEXT PRIMARY KEY,           -- default 'default'
    cash_balance REAL NOT NULL DEFAULT 10000.0,
    created_at   TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS watchlist (
    id       TEXT PRIMARY KEY,               -- UUID
    user_id  TEXT NOT NULL DEFAULT 'default',
    ticker   TEXT NOT NULL,
    added_at TEXT NOT NULL,
    UNIQUE (user_id, ticker)
);

CREATE TABLE IF NOT EXISTS positions (
    id         TEXT PRIMARY KEY,             -- UUID
    user_id    TEXT NOT NULL DEFAULT 'default',
    ticker     TEXT NOT NULL,
    quantity   REAL NOT NULL,                -- fractional shares supported
    avg_cost   REAL NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE (user_id, ticker)
);

CREATE TABLE IF NOT EXISTS trades (
    id          TEXT PRIMARY KEY,            -- UUID
    user_id     TEXT NOT NULL DEFAULT 'default',
    ticker      TEXT NOT NULL,
    side        TEXT NOT NULL,               -- 'buy' or 'sell'
    quantity    REAL NOT NULL,               -- fractional shares supported
    price       REAL NOT NULL,
    executed_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS portfolio_snapshots (
    id          TEXT PRIMARY KEY,            -- UUID
    user_id     TEXT NOT NULL DEFAULT 'default',
    total_value REAL NOT NULL,
    recorded_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS chat_messages (
    id         TEXT PRIMARY KEY,             -- UUID
    user_id    TEXT NOT NULL DEFAULT 'default',
    role       TEXT NOT NULL,                -- 'user' or 'assistant'
    content    TEXT NOT NULL,
    actions    TEXT,                         -- JSON (display-only); null for user turns
    created_at TEXT NOT NULL
);

-- Indexes for the common single-user access patterns.
CREATE INDEX IF NOT EXISTS idx_watchlist_user ON watchlist (user_id);
CREATE INDEX IF NOT EXISTS idx_positions_user ON positions (user_id);
CREATE INDEX IF NOT EXISTS idx_trades_user_time ON trades (user_id, executed_at);
CREATE INDEX IF NOT EXISTS idx_snapshots_user_time ON portfolio_snapshots (user_id, recorded_at);
CREATE INDEX IF NOT EXISTS idx_chat_user_time ON chat_messages (user_id, created_at);
