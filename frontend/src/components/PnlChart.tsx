'use client';

import {
  Area,
  AreaChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import type { Snapshot } from '@/lib/types';
import { money } from '@/lib/format';

interface PnlChartProps {
  snapshots: Snapshot[];
}

const START_CASH = 10000;

export function PnlChart({ snapshots }: PnlChartProps) {
  if (snapshots.length < 2) {
    return (
      <p
        data-testid="pnl-chart"
        className="flex h-full items-center justify-center text-2xs uppercase tracking-widest text-ink-faint"
      >
        Accruing history…
      </p>
    );
  }

  const data = snapshots.map((s) => ({
    t: new Date(s.recorded_at).getTime(),
    value: s.total_value,
  }));

  const latest = data[data.length - 1].value;
  const up = latest >= START_CASH;
  const color = up ? '#3fb950' : '#f85149';

  const values = data.map((d) => d.value);
  const min = Math.min(...values, START_CASH);
  const max = Math.max(...values, START_CASH);
  const pad = (max - min) * 0.1 || 10;

  return (
    <div data-testid="pnl-chart" className="h-full w-full">
    <ResponsiveContainer width="100%" height="100%">
      <AreaChart data={data} margin={{ top: 8, right: 8, bottom: 4, left: 8 }}>
        <defs>
          <linearGradient id="pnlFill" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor={color} stopOpacity={0.3} />
            <stop offset="100%" stopColor={color} stopOpacity={0} />
          </linearGradient>
        </defs>
        <XAxis dataKey="t" hide />
        <YAxis domain={[min - pad, max + pad]} hide />
        <Tooltip
          contentStyle={{
            background: '#161b22',
            border: '1px solid #30363d',
            borderRadius: 6,
            fontFamily: 'var(--font-mono), monospace',
            fontSize: 11,
          }}
          labelFormatter={(t) => new Date(t as number).toLocaleTimeString()}
          formatter={(v) => [money(v as number), 'Value']}
        />
        <Area
          type="monotone"
          dataKey="value"
          stroke={color}
          strokeWidth={2}
          fill="url(#pnlFill)"
          isAnimationActive={false}
          dot={false}
        />
      </AreaChart>
    </ResponsiveContainer>
    </div>
  );
}
