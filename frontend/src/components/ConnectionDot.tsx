import type { ConnectionStatus } from '@/lib/types';

const CONFIG: Record<ConnectionStatus, { color: string; label: string; pulse: boolean }> = {
  connected: { color: 'bg-up', label: 'Live', pulse: false },
  reconnecting: { color: 'bg-accent', label: 'Reconnecting', pulse: true },
  disconnected: { color: 'bg-down', label: 'Offline', pulse: true },
};

export function ConnectionDot({ status }: { status: ConnectionStatus }) {
  const cfg = CONFIG[status];
  return (
    <div
      className="flex items-center gap-2"
      role="status"
      aria-label={`Stream ${cfg.label}`}
      data-testid="connection-status"
      data-status={status}
    >
      <span
        className={`h-2 w-2 rounded-full ${cfg.color} ${cfg.pulse ? 'animate-pulse-dot' : ''}`}
      />
      <span className="text-2xs font-mono uppercase tracking-wider text-ink-dim">{cfg.label}</span>
    </div>
  );
}
