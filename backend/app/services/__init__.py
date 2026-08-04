"""Business-logic services for FinAlly.

Services hold all portfolio and watchlist business logic. They read/write the
database exclusively through ``app.db`` repositories (never raw SQL) and read
live prices from the market ``PriceCache``. Routers in ``app.api`` are thin
wrappers over these functions.
"""
