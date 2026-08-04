'use client';

import type { Portfolio } from '@/lib/types';
import type { TickerState } from '@/lib/usePriceStream';
import { money, percent, price, qty, signClass } from '@/lib/format';

interface PositionsTableProps {
  portfolio: Portfolio | null;
  prices: Record<string, TickerState>;
  onSelect: (ticker: string) => void;
}

export function PositionsTable({ portfolio, prices, onSelect }: PositionsTableProps) {
  const positions = portfolio?.positions ?? [];

  if (positions.length === 0) {
    return (
      <p
        data-testid="positions-table"
        className="p-4 text-center text-2xs uppercase tracking-widest text-ink-faint"
      >
        No open positions
      </p>
    );
  }

  return (
    <table data-testid="positions-table" className="w-full text-right font-mono text-xs">
      <thead className="sticky top-0 bg-panel">
        <tr className="text-2xs uppercase tracking-wider text-ink-faint">
          <th className="px-2 py-1.5 text-left font-normal">Sym</th>
          <th className="px-2 py-1.5 font-normal">Qty</th>
          <th className="px-2 py-1.5 font-normal">Avg</th>
          <th className="px-2 py-1.5 font-normal">Last</th>
          <th className="px-2 py-1.5 font-normal">Value</th>
          <th className="px-2 py-1.5 font-normal">P&L</th>
        </tr>
      </thead>
      <tbody>
        {positions.map((p) => {
          // Prefer the live streamed price; fall back to the snapshot price.
          const cur = prices[p.ticker]?.price ?? p.current_price;
          const value = cur * p.quantity;
          const pnl = value - p.avg_cost * p.quantity;
          const pnlPct = p.avg_cost > 0 ? (pnl / (p.avg_cost * p.quantity)) * 100 : 0;
          return (
            <tr
              key={p.ticker}
              data-testid="position-row"
              data-ticker={p.ticker}
              onClick={() => onSelect(p.ticker)}
              className="cursor-pointer border-t border-border-muted transition hover:bg-raised/40"
            >
              <td className="px-2 py-1.5 text-left font-semibold text-ink">{p.ticker}</td>
              <td className="tnum px-2 py-1.5 text-ink-dim">{qty(p.quantity)}</td>
              <td className="tnum px-2 py-1.5 text-ink-dim">{price(p.avg_cost)}</td>
              <td className="tnum px-2 py-1.5 text-ink">{price(cur)}</td>
              <td className="tnum px-2 py-1.5 text-ink">{money(value)}</td>
              <td className={`tnum px-2 py-1.5 ${signClass(pnl)}`}>
                {money(pnl, { sign: true })}
                <span className="ml-1 opacity-75">{percent(pnlPct)}</span>
              </td>
            </tr>
          );
        })}
      </tbody>
    </table>
  );
}
