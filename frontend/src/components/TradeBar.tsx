'use client';

import { useEffect, useState } from 'react';
import type { Side } from '@/lib/types';
import type { TickerState } from '@/lib/usePriceStream';
import { money } from '@/lib/format';

interface TradeBarProps {
  selected: string | null;
  prices: Record<string, TickerState>;
  cash: number | null;
  onTrade: (ticker: string, quantity: number, side: Side) => Promise<void>;
}

export function TradeBar({ selected, prices, cash, onTrade }: TradeBarProps) {
  const [ticker, setTicker] = useState('');
  const [quantity, setQuantity] = useState('');
  const [busy, setBusy] = useState<Side | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [ok, setOk] = useState<string | null>(null);

  // Follow the selected watchlist ticker unless the user has typed their own.
  const [touched, setTouched] = useState(false);
  useEffect(() => {
    if (!touched && selected) setTicker(selected);
  }, [selected, touched]);

  const sym = ticker.trim().toUpperCase();
  const qtyNum = Number(quantity);
  const livePrice = prices[sym]?.price ?? null;
  const estCost = livePrice && qtyNum > 0 ? livePrice * qtyNum : null;

  const submit = async (side: Side) => {
    setError(null);
    setOk(null);
    if (!/^[A-Z]{1,5}$/.test(sym)) {
      setError('Enter a valid ticker (1–5 letters)');
      return;
    }
    if (!(qtyNum > 0)) {
      setError('Enter a quantity greater than 0');
      return;
    }
    setBusy(side);
    try {
      await onTrade(sym, qtyNum, side);
      setOk(`${side === 'buy' ? 'Bought' : 'Sold'} ${qtyNum} ${sym}`);
      setQuantity('');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Trade failed');
    } finally {
      setBusy(null);
    }
  };

  return (
    <div className="flex h-full flex-col justify-center gap-3 p-3">
      <div className="flex flex-wrap items-end gap-3">
        <Field label="Ticker">
          <input
            aria-label="Trade ticker"
            data-testid="trade-ticker"
            value={ticker}
            onChange={(e) => {
              setTicker(e.target.value);
              setTouched(true);
            }}
            placeholder="AAPL"
            maxLength={5}
            className="tnum w-24 rounded border border-border bg-base px-2.5 py-1.5 font-mono text-sm uppercase text-ink placeholder:text-ink-faint focus:border-blue focus:outline-none"
          />
        </Field>
        <Field label="Quantity">
          <input
            aria-label="Trade quantity"
            data-testid="trade-quantity"
            value={quantity}
            onChange={(e) => setQuantity(e.target.value)}
            inputMode="decimal"
            placeholder="0"
            className="tnum w-28 rounded border border-border bg-base px-2.5 py-1.5 font-mono text-sm text-ink placeholder:text-ink-faint focus:border-blue focus:outline-none"
          />
        </Field>

        <div className="flex gap-2">
          <button
            onClick={() => submit('buy')}
            disabled={busy !== null}
            data-testid="trade-buy"
            className="rounded-md bg-up/15 px-4 py-1.5 font-mono text-sm font-semibold text-up transition hover:bg-up/25 disabled:opacity-50"
          >
            {busy === 'buy' ? '…' : 'Buy'}
          </button>
          <button
            onClick={() => submit('sell')}
            disabled={busy !== null}
            data-testid="trade-sell"
            className="rounded-md bg-down/15 px-4 py-1.5 font-mono text-sm font-semibold text-down transition hover:bg-down/25 disabled:opacity-50"
          >
            {busy === 'sell' ? '…' : 'Sell'}
          </button>
        </div>

        <div className="ml-auto flex flex-col items-end leading-tight">
          {livePrice !== null && (
            <span className="tnum font-mono text-2xs text-ink-dim">
              Mkt {money(livePrice)}
            </span>
          )}
          {estCost !== null && (
            <span className="tnum font-mono text-xs text-ink">≈ {money(estCost)}</span>
          )}
        </div>
      </div>

      <div className="min-h-[1rem] text-2xs" aria-live="polite">
        {error ? (
          <span role="alert" className="text-down">
            {error}
          </span>
        ) : ok ? (
          <span className="text-up">{ok}</span>
        ) : (
          <span className="text-ink-faint">
            Market order · instant fill{cash !== null ? ` · ${money(cash)} available` : ''}
          </span>
        )}
      </div>
    </div>
  );
}

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <label className="flex flex-col gap-1">
      <span className="panel-label">{label}</span>
      {children}
    </label>
  );
}
