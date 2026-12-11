import type { ReactNode } from 'react';

interface PanelProps {
  title?: string;
  subtitle?: string;
  actions?: ReactNode;
  children: ReactNode;
  className?: string;
}

export function Panel({ title, subtitle, actions, children, className = '' }: PanelProps) {
  return (
    <section className={`bg-panel border border-borderline rounded-sm ${className}`} aria-label={title}>
      {(title || actions) && (
        <div className="flex items-center justify-between gap-4 border-b border-borderline px-4 py-3">
          <div>
            {title && <h2 className="text-sm font-semibold tracking-tight text-slate-100">{title}</h2>}
            {subtitle && <p className="text-xs text-slate-400 mt-0.5">{subtitle}</p>}
          </div>
          {actions && <div className="flex items-center gap-2">{actions}</div>}
        </div>
      )}
      <div className="p-4">{children}</div>
    </section>
  );
}
