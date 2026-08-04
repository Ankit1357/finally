'use client';

import { ResponsiveContainer, Treemap } from 'recharts';
import type { Portfolio } from '@/lib/types';
import type { TickerState } from '@/lib/usePriceStream';
import { percent } from '@/lib/format';

interface HeatmapProps {
  portfolio: Portfolio | null;
  prices: Record<string, TickerState>;
  onSelect: (ticker: string) => void;
}

interface Node {
  ticker: string;
  size: number;
  pnlPct: number;
}

// P&L → background color. Green above cost, red below, muted near flat.
function pnlColor(pct: number): string {
  const clamped = Math.max(-5, Math.min(5, pct));
  const intensity = Math.min(0.5, Math.abs(clamped) / 5 * 0.5) + 0.08;
  if (clamped > 0.05) return `rgba(63,185,80,${intensity})`;
  if (clamped < -0.05) return `rgba(248,81,73,${intensity})`;
  return 'rgba(139,148,158,0.12)';
}

export function Heatmap({ portfolio, prices, onSelect }: HeatmapProps) {
  const positions = portfolio?.positions ?? [];
  const data: Node[] = positions.map((p) => {
    const cur = prices[p.ticker]?.price ?? p.current_price;
    const value = cur * p.quantity;
    const cost = p.avg_cost * p.quantity;
    return {
      ticker: p.ticker,
      size: Math.max(value, 0.01),
      pnlPct: cost > 0 ? ((value - cost) / cost) * 100 : 0,
    };
  });

  if (data.length === 0) {
    return (
      <p
        data-testid="portfolio-heatmap"
        className="flex h-full items-center justify-center text-2xs uppercase tracking-widest text-ink-faint"
      >
        No positions to allocate
      </p>
    );
  }

  return (
    <div data-testid="portfolio-heatmap" className="h-full w-full">
      <ResponsiveContainer width="100%" height="100%">
        <Treemap
          data={data}
          dataKey="size"
          stroke="#0d1117"
          isAnimationActive={false}
          content={<Cell onSelect={onSelect} />}
        />
      </ResponsiveContainer>
    </div>
  );
}

// Recharts passes node geometry as props to the content renderer.
interface CellProps {
  x?: number;
  y?: number;
  width?: number;
  height?: number;
  ticker?: string;
  pnlPct?: number;
  onSelect: (ticker: string) => void;
}

function Cell({ x = 0, y = 0, width = 0, height = 0, ticker, pnlPct = 0, onSelect }: CellProps) {
  if (!ticker || width <= 0 || height <= 0) return null;
  const showLabel = width > 44 && height > 26;
  return (
    <g
      onClick={() => onSelect(ticker)}
      style={{ cursor: 'pointer' }}
    >
      <rect x={x} y={y} width={width} height={height} fill={pnlColor(pnlPct)} stroke="#0d1117" />
      {showLabel && (
        <>
          <text
            x={x + 6}
            y={y + 16}
            fill="#e6edf3"
            fontSize={11}
            fontFamily="var(--font-mono), monospace"
            fontWeight={600}
          >
            {ticker}
          </text>
          <text
            x={x + 6}
            y={y + 29}
            fill={pnlPct >= 0 ? '#3fb950' : '#f85149'}
            fontSize={10}
            fontFamily="var(--font-mono), monospace"
          >
            {percent(pnlPct)}
          </text>
        </>
      )}
    </g>
  );
}
