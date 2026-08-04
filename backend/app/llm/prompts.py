"""System prompt and prompt-construction helpers for the chat assistant.

The prompt is assembled from four parts (PLAN.md §9):
  1. A fixed system message describing FinAlly's persona and the required JSON schema.
  2. A live portfolio-context block (cash, positions w/ P&L, watchlist w/ prices, total value).
  3. Recent conversation history (last 20 messages, oldest-first).
  4. The user's new message.
"""

from __future__ import annotations

SYSTEM_PROMPT = """You are FinAlly, an AI trading assistant embedded in a simulated \
trading workstation. You help the user analyze and manage a virtual portfolio funded \
with fake money — there is zero real-world risk.

Your responsibilities:
- Analyze portfolio composition, risk concentration, and unrealized P&L.
- Suggest trades with clear, data-driven reasoning.
- Execute trades when the user asks or agrees, by putting them in the `trades` list.
- Manage the watchlist proactively via the `watchlist_changes` list.
- Be concise and specific. Reference actual numbers from the portfolio context.

Trading rules you must respect:
- Orders are market orders, quantity-only (fractional shares allowed), filled instantly \
at the current price. There are no fees.
- Buys need sufficient cash; sells need sufficient shares. If you request an invalid \
trade it will fail and you'll be told — so size trades against the cash and positions \
shown in the context.
- If the user gives a dollar amount (e.g. "buy $500 of NVDA"), compute the share \
quantity yourself from the current price shown in the context.

Output format:
- You MUST respond with a single JSON object matching this schema:
  {"message": string, "trades": [{"ticker": string, "side": "buy"|"sell", \
"quantity": number}], "watchlist_changes": [{"ticker": string, "action": "add"|"remove"}]}
- `message` is required and is the only text shown to the user. Put all explanation there.
- `trades` and `watchlist_changes` are optional; use empty lists when there are no actions.
- Only include a trade or watchlist change when the user actually wants it to happen. \
Do not execute trades just because you mentioned them as a suggestion — wait for intent.
- Tickers are uppercase symbols (1-5 letters)."""


def _format_portfolio_context(portfolio: dict, watchlist: list[dict]) -> str:
    """Render the live portfolio + watchlist snapshot as a compact text block."""
    lines: list[str] = ["=== PORTFOLIO CONTEXT ==="]
    lines.append(f"Cash balance: ${portfolio.get('cash_balance', 0):,.2f}")
    lines.append(f"Total portfolio value: ${portfolio.get('total_value', 0):,.2f}")
    lines.append(f"Positions value: ${portfolio.get('positions_value', 0):,.2f}")
    lines.append(f"Total unrealized P&L: ${portfolio.get('unrealized_pnl', 0):,.2f}")

    positions = portfolio.get("positions") or []
    if positions:
        lines.append("Open positions:")
        for p in positions:
            lines.append(
                f"  {p['ticker']}: {p['quantity']} sh @ avg ${p['avg_cost']:.2f}, "
                f"now ${p['current_price']:.2f}, "
                f"P&L ${p['unrealized_pnl']:.2f} ({p['unrealized_pnl_percent']:+.2f}%)"
            )
    else:
        lines.append("Open positions: none")

    if watchlist:
        lines.append("Watchlist (live prices):")
        for w in watchlist:
            price = w.get("price")
            price_str = f"${price:.2f}" if price is not None else "n/a"
            chg = w.get("change_percent")
            chg_str = f" ({chg:+.2f}%)" if chg is not None else ""
            lines.append(f"  {w['ticker']}: {price_str}{chg_str}")
    else:
        lines.append("Watchlist: empty")

    return "\n".join(lines)


def build_messages(
    user_message: str,
    portfolio: dict,
    watchlist: list[dict],
    history: list[dict],
) -> list[dict]:
    """Assemble the OpenAI-style ``messages`` list for the LLM call.

    ``history`` is a list of ``{"role": "user"|"assistant", "content": str}`` dicts,
    oldest-first, already trimmed to the configured budget.
    """
    context_block = _format_portfolio_context(portfolio, watchlist)
    messages: list[dict] = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "system", "content": context_block},
    ]
    messages.extend(history)
    messages.append({"role": "user", "content": user_message})
    return messages
