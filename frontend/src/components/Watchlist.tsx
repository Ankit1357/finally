'use client';

import { useState } from 'react';
import type { TickerState } from '@/lib/usePriceStream';
import type { WatchlistItem } from '@/lib/types';
import { percent, signClass } from '@/lib/format';
import { FlashPrice } from './FlashPrice';
import { Sparkline } from './Sparkline';

interface WatchlistProps {
  items: WatchlistItem[];
  prices: Record<string, TickerState>;
  selected: string | null;
  onSelect: (ticker: string) => void;
  onAdd: (ticker: string) => Promise<void>;
  onRemove: (ticker: string) => Promise<void>;
}

export function Watchlist({
  items,
  prices,
  selected,
  onSelect,
  onAdd,
  onRemove,
}: WatchlistProps) {
  const [draft, setDraft] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const submitAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    const ticker = draft.trim().toUpperCase();
    if (!ticker) return;
    if (!/^[A-Z]{1,5}$/.test(ticker)) {
      setError('Use 1–5 letters');
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await onAdd(ticker);
      setDraft('');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not add ticker');
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="flex h-full flex-col">
      <form onSubmit={submitAdd} className="flex gap-1.5 border-b border-border-muted p-2">
        <input
          aria-label="Add ticker"
          value={draft}
          onChange={(e) => {
            setDraft(e.target.value);
            if (error) setError(null);
          }}
          placeholder="Add ticker…"
          maxLength={5}
          data-testid="add-ticker-input"
          className="tnum min-w-0 flex-1 rounded border border-border bg-base px-2 py-1 font-mono text-xs uppercase text-ink placeholder:text-ink-faint focus:border-blue focus:outline-none"
        />
        <button
          type="submit"
          disabled={busy}
          data-testid="add-ticker-submit"
          className="rounded bg-blue/15 px-2.5 py-1 font-mono text-xs font-semibold text-blue transition hover:bg-blue/25 disabled:opacity-50"
        >
          Add
        </button>
      </form>
      {error && (
        <p role="alert" className="border-b border-border-muted px-2 py-1 text-2xs text-down">
          {error}
        </p>
      )}

      <div className="min-h-0 flex-1 overflow-auto" data-testid="watchlist">
        {items.length === 0 ? (
          <p className="p-4 text-center text-2xs uppercase tracking-widest text-ink-faint">
            No tickers yet
          </p>
        ) : (
          <ul>
            {items.map((item) => {
              const live = prices[item.ticker];
              const changePct = live
                ? live.previousPrice
                  ? ((live.price - live.previousPrice) / live.previousPrice) * 100
                  : 0
                : item.change_percent;
              const isSelected = selected === item.ticker;
              return (
                <li
                  key={item.ticker}
                  data-testid="watchlist-row"
                  data-ticker={item.ticker}
                  className={`group grid grid-cols-[1fr_auto] items-center gap-x-2 border-l-2 px-2.5 py-1.5 transition ${
                    isSelected
                      ? 'border-l-accent bg-accent/5'
                      : 'border-l-transparent hover:bg-raised/40'
                  }`}
                >
                  <button
                    onClick={() => onSelect(item.ticker)}
                    aria-pressed={isSelected}
                    className="tnum text-left font-mono text-sm font-semibold text-ink"
                  >
                    {item.ticker}
                  </button>
                  <FlashPrice
                    value={live?.price ?? item.price ?? null}
                    version={live?.version}
                    className="justify-self-end text-sm text-ink"
                    data-testid="watchlist-price"
                  />
                  <div className="flex items-center gap-1.5">
                    <Sparkline data={live?.spark ?? []} />
                    <button
                      onClick={() => void onRemove(item.ticker)}
                      data-testid="remove-ticker"
                      aria-label={`Remove ${item.ticker}`}
                      className="text-ink-faint opacity-0 transition hover:text-down focus:opacity-100 group-hover:opacity-100"
                    >
                      ✕
                    </button>
                  </div>
                  <span
                    className={`tnum justify-self-end font-mono text-2xs ${signClass(changePct)}`}
                  >
                    {percent(changePct)}
                  </span>
                </li>
              );
            })}
          </ul>
        )}
      </div>
    </div>
  );
}
