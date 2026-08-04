interface PanelProps {
  label: string;
  right?: React.ReactNode;
  className?: string;
  bodyClassName?: string;
  children: React.ReactNode;
}

export function Panel({ label, right, className = '', bodyClassName = '', children }: PanelProps) {
  return (
    <section className={`panel flex min-h-0 flex-col overflow-hidden ${className}`}>
      <div className="flex items-center justify-between border-b border-border-muted px-3 py-2">
        <span className="panel-label">{label}</span>
        {right}
      </div>
      <div className={`min-h-0 flex-1 overflow-auto ${bodyClassName}`}>{children}</div>
    </section>
  );
}
