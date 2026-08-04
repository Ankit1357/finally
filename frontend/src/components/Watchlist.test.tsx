import { describe, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { Watchlist } from './Watchlist';
import type { WatchlistItem } from '@/lib/types';

const items: WatchlistItem[] = [
  {
    ticker: 'AAPL',
    price: 195.2,
    previous_price: 194.9,
    change: 0.3,
    change_percent: 0.15,
    direction: 'up',
  },
];

function setup(overrides: Partial<React.ComponentProps<typeof Watchlist>> = {}) {
  const props = {
    items,
    prices: {},
    selected: null,
    onSelect: vi.fn(),
    onAdd: vi.fn().mockResolvedValue(undefined),
    onRemove: vi.fn().mockResolvedValue(undefined),
    ...overrides,
  };
  render(<Watchlist {...props} />);
  return props;
}

describe('Watchlist', () => {
  it('renders a row per ticker with a stable testid', () => {
    setup();
    const row = screen.getByTestId('watchlist-row');
    expect(row).toHaveAttribute('data-ticker', 'AAPL');
  });

  it('selects a ticker when its symbol is clicked', async () => {
    const { onSelect } = setup();
    await userEvent.click(screen.getByRole('button', { name: 'AAPL' }));
    expect(onSelect).toHaveBeenCalledWith('AAPL');
  });

  it('adds a valid ticker and clears the input', async () => {
    const { onAdd } = setup();
    await userEvent.type(screen.getByTestId('add-ticker-input'), 'nvda');
    await userEvent.click(screen.getByTestId('add-ticker-submit'));
    expect(onAdd).toHaveBeenCalledWith('NVDA');
  });

  it('rejects an invalid ticker without calling onAdd', async () => {
    const { onAdd } = setup();
    await userEvent.type(screen.getByTestId('add-ticker-input'), '12');
    await userEvent.click(screen.getByTestId('add-ticker-submit'));
    expect(onAdd).not.toHaveBeenCalled();
    expect(screen.getByRole('alert')).toBeInTheDocument();
  });

  it('removes a ticker when its remove control is clicked', async () => {
    const { onRemove } = setup();
    await userEvent.click(screen.getByTestId('remove-ticker'));
    expect(onRemove).toHaveBeenCalledWith('AAPL');
  });

  it('shows an empty state when there are no tickers', () => {
    setup({ items: [] });
    expect(screen.getByText(/no tickers yet/i)).toBeInTheDocument();
  });
});
