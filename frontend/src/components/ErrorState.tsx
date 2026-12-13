import { AlertTriangle } from 'lucide-react';

export function ErrorState({
  title = 'Request Failed',
  message,
  onRetry,
}: {
  title?: string;
  message: string;
  onRetry?: () => void;
}) {
  return (
    <div
      role="alert"
      className="flex flex-col items-start justify-between gap-3 border border-status-critical bg-panel p-4 rounded-sm"
    >
      <div className="flex items-start gap-2.5">
        <AlertTriangle className="h-4 w-4 text-status-critical shrink-0 mt-0.5" aria-hidden="true" />
        <div>
          <p className="text-sm font-medium text-status-critical">{title}</p>
          <p className="text-xs font-mono [color:var(--color-text-secondary)] mt-0.5">{message}</p>
        </div>
      </div>
      {onRetry && (
        <button
          type="button"
          onClick={onRetry}
          className="border border-borderline bg-canvas px-3 py-1.5 text-xs font-mono [color:var(--color-text-primary)] hover:border-status-info rounded-sm"
        >
          Retry
        </button>
      )}
    </div>
  );
}
