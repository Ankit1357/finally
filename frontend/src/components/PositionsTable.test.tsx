import { describe, expect, it, vi } from 'vitest';
import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { PositionsTable } from './PositionsTable';
import type { Portfolio } from '@/lib/types';
import type { TickerState } from '@/lib/usePriceStream';

const portfolio: Portfolio = {
  cash_balance: 5000,
  total_value: 7000,
  positions_value: 2000,
  unrealized_pnl: 100,
  positions: [
    {
      ticker: 'AAPL',
      quantity: 10,
      avg_cost: 190,
      current_price: 195,
      market_value: 1950,
      unrealized_pnl: 50,
      unrealized_pnl_percent: 2.63,
    },
  ],
};

describe('PositionsTable', () => {
  it('recomputes value and P&L from the live streamed price', () => {
    // Live price 200 overrides the snapshot's 195: value = 2000, P&L = +100.
    const prices: Record<string, TickerState> = {
      AAPL: {
        ticker: 'AAPL',
        price: 200,
        previousPrice: 199,
        direction: 'up',
        timestamp: '',
        spark: [199, 200],
        version: 2,
      },
    };
    render(<PositionsTable portfolio={portfolio} prices={prices} onSelect={vi.fn()} />);
    const row = screen.getByTestId('position-row');
    expect(row).toHaveAttribute('data-ticker', 'AAPL');
    // 10 * 200 = 2000 market value.
    expect(within(row).getByText('$2,000.00')).toBeInTheDocument();
    // (200 - 190) * 10 = +100 P&L.
    expect(within(row).getByText('+$100.00')).toBeInTheDocument();
  });

  it('falls back to the snapshot price when no live tick exists', () => {
    render(<PositionsTable portfolio={portfolio} prices={{}} onSelect={vi.fn()} />);
    const row = screen.getByTestId('position-row');
    // 10 * 195 = 1950.
    expect(within(row).getByText('$1,950.00')).toBeInTheDocument();
  });

  it('selects the ticker when a row is clicked', async () => {
    const onSelect = vi.fn();
    render(<PositionsTable portfolio={portfolio} prices={{}} onSelect={onSelect} />);
    await userEvent.click(screen.getByTestId('position-row'));
    expect(onSelect).toHaveBeenCalledWith('AAPL');
  });

  it('shows an empty state with no positions', () => {
    render(
      <PositionsTable
        portfolio={{ ...portfolio, positions: [] }}
        prices={{}}
        onSelect={vi.fn()}
      />,
    );
    expect(screen.getByText(/no open positions/i)).toBeInTheDocument();
  });
});
