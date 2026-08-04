import { describe, expect, it, vi } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { Chat } from './Chat';
import type { ChatResponse } from '@/lib/types';

describe('Chat', () => {
  it('renders a user message then the assistant response', async () => {
    const onSend = vi.fn().mockResolvedValue({
      message: 'Bought 10 AAPL at $195.20.',
      trades: [{ ticker: 'AAPL', side: 'buy', quantity: 10, price: 195.2, status: 'executed' }],
    } satisfies ChatResponse);

    render(<Chat onSend={onSend} />);
    await userEvent.type(screen.getByTestId('chat-input'), 'buy 10 apple');
    await userEvent.click(screen.getByTestId('chat-send'));

    // User bubble appears immediately.
    const user = await screen.findByText('buy 10 apple');
    expect(user.closest('[data-testid="chat-message"]')).toHaveAttribute('data-role', 'user');

    // Assistant reply and inline action chip render after the promise resolves.
    const reply = await screen.findByText('Bought 10 AAPL at $195.20.');
    expect(reply.closest('[data-testid="chat-message"]')).toHaveAttribute(
      'data-role',
      'assistant',
    );
    expect(screen.getByTestId('chat-action')).toHaveTextContent('Bought 10 AAPL');
  });

  it('shows a loading indicator while awaiting the response', async () => {
    let resolve!: (v: ChatResponse) => void;
    const onSend = vi.fn().mockReturnValue(new Promise<ChatResponse>((r) => (resolve = r)));

    render(<Chat onSend={onSend} />);
    await userEvent.type(screen.getByTestId('chat-input'), 'hello');
    await userEvent.click(screen.getByTestId('chat-send'));

    expect(screen.getByText(/thinking/i)).toBeInTheDocument();

    resolve({ message: 'Hi there.' });
    await waitFor(() => expect(screen.queryByText(/thinking/i)).not.toBeInTheDocument());
    expect(screen.getByText('Hi there.')).toBeInTheDocument();
  });

  it('surfaces an error message when the send fails', async () => {
    const onSend = vi.fn().mockRejectedValue(new Error('Insufficient cash'));
    render(<Chat onSend={onSend} />);
    await userEvent.type(screen.getByTestId('chat-input'), 'buy 999 aapl');
    await userEvent.click(screen.getByTestId('chat-send'));
    expect(await screen.findByText(/Insufficient cash/)).toBeInTheDocument();
  });
});
