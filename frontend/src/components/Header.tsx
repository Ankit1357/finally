import type { ConnectionStatus, Portfolio } from '@/lib/types';
import { money, percent, signClass } from '@/lib/format';
import { ConnectionDot } from './ConnectionDot';

interface HeaderProps {
  portfolio: Portfolio | null;
  status: ConnectionStatus;
}

const START_CASH = 10000;

export function Header({ portfolio, status }: HeaderProps) {
  const total = portfolio?.total_value ?? null;
  const cash = portfolio?.cash_balance ?? null;
  const pnl = total === null ? null : total - START_CASH;
  const pnlPct = pnl === null ? null : (pnl / START_CASH) * 100;

  return (
    <header className="flex items-center justify-between border-b border-border bg-panel/60 px-4 py-2.5 backdrop-blur">
      <div className="flex items-baseline gap-2.5">
        {/* Wordmark: the "ally" is the accent — the copilot is the point. */}
        <span className="font-mono text-lg font-bold tracking-tight text-ink">
          Fin<span className="text-accent">Ally</span>
        </span>
        <span className="hidden text-2xs uppercase tracking-[0.2em] text-ink-faint sm:inline">
          Trading Workstation
        </span>
      </div>

      <div className="flex items-center gap-6">
        <Metric label="Total Value">
          <span
            data-testid="portfolio-total"
            className="tnum font-mono text-base font-semibold text-ink"
          >
            {money(total)}
          </span>
        </Metric>
        <Metric label="Day P&L">
          <span className={`tnum font-mono text-base font-semibold ${signClass(pnl)}`}>
            {money(pnl, { sign: true })}
            <span className="ml-1 text-xs opacity-80">({percent(pnlPct)})</span>
          </span>
        </Metric>
        <Metric label="Cash">
          <span
            data-testid="cash-balance"
            className="tnum font-mono text-base font-semibold text-blue"
          >
            {money(cash)}
          </span>
        </Metric>
        <div className="pl-2">
          <ConnectionDot status={status} />
        </div>
      </div>
    </header>
  );
}

function Metric({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="flex flex-col items-end leading-none">
      <span className="panel-label mb-1">{label}</span>
      {children}
    </div>
  );
}
