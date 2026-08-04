'use client';

import { useCallback, useEffect, useState } from 'react';
import { api } from '@/lib/api';
import { usePriceStream } from '@/lib/usePriceStream';
import type { ChatResponse, Portfolio, Side, Snapshot, WatchlistItem } from '@/lib/types';
import { Header } from '@/components/Header';
import { Panel } from '@/components/Panel';
import { Watchlist } from '@/components/Watchlist';
import { PriceChart } from '@/components/PriceChart';
import { TradeBar } from '@/components/TradeBar';
import { PositionsTable } from '@/components/PositionsTable';
import { Heatmap } from '@/components/Heatmap';
import { PnlChart } from '@/components/PnlChart';
import { Chat } from '@/components/Chat';

export default function Home() {
  const { prices, status } = usePriceStream();
  const [portfolio, setPortfolio] = useState<Portfolio | null>(null);
  const [watchlist, setWatchlist] = useState<WatchlistItem[]>([]);
  const [snapshots, setSnapshots] = useState<Snapshot[]>([]);
  const [selected, setSelected] = useState<string | null>(null);
  const [chatOpen, setChatOpen] = useState(true);

  const refreshPortfolio = useCallback(async () => {
    try {
      setPortfolio(await api.getPortfolio());
    } catch {
      // Backend may not be up yet during dev; header shows placeholders.
    }
  }, []);

  const refreshWatchlist = useCallback(async () => {
    try {
      const { watchlist: list } = await api.getWatchlist();
      setWatchlist(list);
      setSelected((cur) => cur ?? list[0]?.ticker ?? null);
    } catch {
      // ignore until backend is live
    }
  }, []);

  const refreshHistory = useCallback(async () => {
    try {
      const { snapshots: snaps } = await api.getHistory();
      setSnapshots(snaps);
    } catch {
      // ignore until backend is live
    }
  }, []);

  useEffect(() => {
    refreshPortfolio();
    refreshWatchlist();
    refreshHistory();
  }, [refreshPortfolio, refreshWatchlist, refreshHistory]);

  // Periodically resync so header P&L, positions, and the value chart track live prices.
  useEffect(() => {
    const id = setInterval(() => {
      refreshPortfolio();
      refreshHistory();
    }, 15000);
    return () => clearInterval(id);
  }, [refreshPortfolio, refreshHistory]);

  const handleTrade = useCallback(
    async (ticker: string, quantity: number, side: Side) => {
      const { portfolio: updated } = await api.trade(ticker, quantity, side);
      setPortfolio(updated);
      void refreshHistory();
    },
    [refreshHistory],
  );

  const handleAdd = useCallback(async (ticker: string) => {
    const { watchlist: list } = await api.addTicker(ticker);
    setWatchlist(list);
    setSelected(ticker);
  }, []);

  const handleRemove = useCallback(
    async (ticker: string) => {
      const { watchlist: list } = await api.removeTicker(ticker);
      setWatchlist(list);
      setSelected((cur) => (cur === ticker ? list[0]?.ticker ?? null : cur));
    },
    [],
  );

  const handleChat = useCallback(
    async (message: string): Promise<ChatResponse> => {
      const res = await api.chat(message);
      if (res.portfolio) setPortfolio(res.portfolio);
      // Chat may have changed the watchlist or executed trades; resync both.
      if (res.watchlist_changes?.length) void refreshWatchlist();
      if (res.trades?.length) void refreshHistory();
      return res;
    },
    [refreshWatchlist, refreshHistory],
  );

  return (
    <div className="flex h-screen flex-col">
      <Header portfolio={portfolio} status={status} />

      <main className="grid min-h-0 flex-1 grid-cols-12 grid-rows-6 gap-2 p-2">
        {/* Watchlist — tall left rail */}
        <div className="col-span-3 row-span-6 min-h-0">
          <Panel label="Watchlist" className="h-full" bodyClassName="!overflow-hidden">
            <Watchlist
              items={watchlist}
              prices={prices}
              selected={selected}
              onSelect={setSelected}
              onAdd={handleAdd}
              onRemove={handleRemove}
            />
          </Panel>
        </div>

        {/* Main chart */}
        <div className={`row-span-4 min-h-0 ${chatOpen ? 'col-span-6' : 'col-span-9'}`}>
          <Panel label={selected ? `Chart · ${selected}` : 'Chart'} className="h-full">
            <PriceChart ticker={selected} live={selected ? prices[selected] : undefined} />
          </Panel>
        </div>

        {/* Chat sidebar — tall right rail (collapsible) */}
        <div className={`col-span-3 row-span-6 min-h-0 ${chatOpen ? '' : 'hidden'}`}>
          <Panel
            label="AI Copilot"
            className="h-full"
            bodyClassName="!overflow-hidden"
            right={
              <button
                onClick={() => setChatOpen(false)}
                className="text-2xs uppercase tracking-wider text-ink-faint transition hover:text-ink"
              >
                Hide
              </button>
            }
          >
            <Chat onSend={handleChat} />
          </Panel>
        </div>

        {/* Trade bar */}
        <div className={`row-span-2 min-h-0 ${chatOpen ? 'col-span-6' : 'col-span-9'}`}>
          <Panel
            label="Trade"
            className="h-full"
            right={
              !chatOpen ? (
                <button
                  onClick={() => setChatOpen(true)}
                  className="text-2xs uppercase tracking-wider text-purple transition hover:text-ink"
                >
                  Show Copilot
                </button>
              ) : undefined
            }
          >
            <TradeBar
              selected={selected}
              prices={prices}
              cash={portfolio?.cash_balance ?? null}
              onTrade={handleTrade}
            />
          </Panel>
        </div>

        {/* Positions table */}
        <div className="col-span-4 row-span-2 min-h-0 col-start-1">
          <Panel label="Positions" className="h-full">
            <PositionsTable portfolio={portfolio} prices={prices} onSelect={setSelected} />
          </Panel>
        </div>

        {/* Portfolio heatmap */}
        <div className="col-span-4 row-span-2 min-h-0">
          <Panel label="Allocation · sized by weight, colored by P&L" className="h-full">
            <Heatmap portfolio={portfolio} prices={prices} onSelect={setSelected} />
          </Panel>
        </div>

        {/* P&L chart */}
        <div className="col-span-4 row-span-2 min-h-0">
          <Panel label="Portfolio Value" className="h-full">
            <PnlChart snapshots={snapshots} />
          </Panel>
        </div>
      </main>
    </div>
  );
}
