'use client';

import { useEffect, useRef, useState } from 'react';
import type { ChatResponse } from '@/lib/types';
import { money, qty } from '@/lib/format';

export interface ChatMessage {
  role: 'user' | 'assistant';
  content: string;
  trades?: ChatResponse['trades'];
  watchlist_changes?: ChatResponse['watchlist_changes'];
}

interface ChatProps {
  onSend: (message: string) => Promise<ChatResponse>;
}

const SUGGESTIONS = [
  'How is my portfolio doing?',
  'Buy $500 of NVDA',
  'What should I watch in tech?',
];

export function Chat({ onSend }: ChatProps) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [draft, setDraft] = useState('');
  const [loading, setLoading] = useState(false);
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: 'smooth' });
  }, [messages, loading]);

  const send = async (text: string) => {
    const message = text.trim();
    if (!message || loading) return;
    setMessages((m) => [...m, { role: 'user', content: message }]);
    setDraft('');
    setLoading(true);
    try {
      const res = await onSend(message);
      setMessages((m) => [
        ...m,
        {
          role: 'assistant',
          content: res.message,
          trades: res.trades,
          watchlist_changes: res.watchlist_changes,
        },
      ]);
    } catch (err) {
      setMessages((m) => [
        ...m,
        {
          role: 'assistant',
          content:
            err instanceof Error
              ? `Something went wrong: ${err.message}`
              : 'Something went wrong. Try again.',
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex h-full flex-col">
      <div
        ref={scrollRef}
        data-testid="chat-messages"
        className="min-h-0 flex-1 space-y-3 overflow-auto p-3"
      >
        {messages.length === 0 && !loading && (
          <div className="space-y-2 pt-2">
            <p className="text-xs text-ink-dim">
              I&apos;m FinAlly. Ask about your portfolio, or tell me to trade and manage your
              watchlist.
            </p>
            <div className="flex flex-col gap-1.5">
              {SUGGESTIONS.map((s) => (
                <button
                  key={s}
                  onClick={() => send(s)}
                  className="rounded border border-border-muted bg-base/60 px-2.5 py-1.5 text-left font-mono text-2xs text-ink-dim transition hover:border-blue hover:text-ink"
                >
                  {s}
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((m, i) => (
          <MessageBubble key={i} message={m} />
        ))}

        {loading && (
          <div className="flex items-center gap-2 text-2xs text-ink-faint" aria-live="polite">
            <span className="flex gap-1">
              <Dot delay="0ms" />
              <Dot delay="150ms" />
              <Dot delay="300ms" />
            </span>
            FinAlly is thinking…
          </div>
        )}
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          void send(draft);
        }}
        className="border-t border-border-muted p-2"
      >
        <div className="flex gap-1.5">
          <input
            aria-label="Message FinAlly"
            data-testid="chat-input"
            value={draft}
            onChange={(e) => setDraft(e.target.value)}
            disabled={loading}
            placeholder="Message FinAlly…"
            className="min-w-0 flex-1 rounded border border-border bg-base px-2.5 py-1.5 text-sm text-ink placeholder:text-ink-faint focus:border-purple focus:outline-none disabled:opacity-60"
          />
          <button
            type="submit"
            disabled={loading || !draft.trim()}
            data-testid="chat-send"
            className="rounded bg-purple px-3 py-1.5 text-sm font-semibold text-white transition hover:bg-purple/85 disabled:opacity-40"
          >
            Send
          </button>
        </div>
      </form>
    </div>
  );
}

function MessageBubble({ message }: { message: ChatMessage }) {
  const isUser = message.role === 'user';
  return (
    <div
      data-testid="chat-message"
      data-role={message.role}
      className={`flex ${isUser ? 'justify-end' : 'justify-start'}`}
    >
      <div
        className={`max-w-[85%] rounded-lg px-3 py-2 text-sm ${
          isUser
            ? 'bg-blue/15 text-ink'
            : 'border border-border-muted bg-base/60 text-ink'
        }`}
      >
        <p className="whitespace-pre-wrap leading-snug">{message.content}</p>
        {(message.trades?.length || message.watchlist_changes?.length) ? (
          <div className="mt-2 space-y-1 border-t border-border-muted pt-2">
            {message.trades?.map((t, i) => (
              <ActionChip
                key={`t${i}`}
                ok={t.status === 'executed'}
                label={`${t.side === 'buy' ? 'Bought' : 'Sold'} ${qty(t.quantity)} ${t.ticker}${
                  t.price ? ` @ ${money(t.price)}` : ''
                }`}
                error={t.error}
              />
            ))}
            {message.watchlist_changes?.map((w, i) => (
              <ActionChip
                key={`w${i}`}
                ok={w.status === 'applied'}
                label={`${w.action === 'add' ? 'Added' : 'Removed'} ${w.ticker}`}
                error={w.error}
              />
            ))}
          </div>
        ) : null}
      </div>
    </div>
  );
}

function ActionChip({ ok, label, error }: { ok: boolean; label: string; error?: string }) {
  return (
    <div
      data-testid="chat-action"
      className={`flex items-center gap-1.5 font-mono text-2xs ${ok ? 'text-up' : 'text-down'}`}
    >
      <span aria-hidden>{ok ? '✓' : '✕'}</span>
      <span>{ok ? label : error || `${label} failed`}</span>
    </div>
  );
}

function Dot({ delay }: { delay: string }) {
  return (
    <span
      className="h-1.5 w-1.5 rounded-full bg-purple animate-pulse-dot"
      style={{ animationDelay: delay }}
    />
  );
}
