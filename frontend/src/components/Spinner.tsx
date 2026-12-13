import { Loader2 } from 'lucide-react';

export function Spinner({ label = 'Loading' }: { label?: string }) {
  return (
    <div className="inline-flex items-center gap-2 text-xs font-mono [color:var(--color-text-secondary)]" role="status" aria-label={label}>
      <Loader2 className="h-4 w-4 animate-spin text-status-info" aria-hidden="true" />
      <span>{label}</span>
    </div>
  );
}
