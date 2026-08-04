import { describe, expect, it } from 'vitest';
import { render, screen } from '@testing-library/react';
import { FlashPrice } from './FlashPrice';

describe('FlashPrice', () => {
  it('renders the formatted price', () => {
    render(<FlashPrice value={195.2} data-testid="p" />);
    expect(screen.getByTestId('p')).toHaveTextContent('195.20');
  });

  it('does not flash on first render', () => {
    render(<FlashPrice value={100} data-testid="p" />);
    expect(screen.getByTestId('p')).not.toHaveAttribute('data-flash');
  });

  it('flashes up when the price increases', () => {
    const { rerender } = render(<FlashPrice value={100} version={1} data-testid="p" />);
    rerender(<FlashPrice value={101} version={2} data-testid="p" />);
    expect(screen.getByTestId('p')).toHaveAttribute('data-flash', 'up');
  });

  it('flashes down when the price decreases', () => {
    const { rerender } = render(<FlashPrice value={100} version={1} data-testid="p" />);
    rerender(<FlashPrice value={99} version={2} data-testid="p" />);
    expect(screen.getByTestId('p')).toHaveAttribute('data-flash', 'down');
  });

  it('shows an em dash for a null price', () => {
    render(<FlashPrice value={null} data-testid="p" />);
    expect(screen.getByTestId('p')).toHaveTextContent('—');
  });
});
