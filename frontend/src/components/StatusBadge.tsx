import type { MachineStatus } from '../api/types';

export interface StatusMeta {
  label: string;
  tokenClass: string;
}

const STATUS_MAP: Record<string, StatusMeta> = {
  NORMAL: {
    label: 'NORMAL',
    tokenClass: 'text-status-normal border-status-normal bg-panel',
  },
  WARNING: {
    label: 'WARNING',
    tokenClass: 'text-status-warning border-status-warning bg-panel',
  },
  CRITICAL: {
    label: 'CRITICAL',
    tokenClass: 'text-status-critical border-status-critical bg-panel',
  },
  UNKNOWN: {
    label: 'UNKNOWN',
    tokenClass: 'text-status-info border-status-info bg-panel',
  },
};

export function getStatusMeta(status: string): StatusMeta {
  const key = (status || 'UNKNOWN').toUpperCase();
  return STATUS_MAP[key] ?? {
    label: key,
    tokenClass: 'text-status-info border-status-info bg-panel',
  };
}

export function StatusBadge({ status }: { status: MachineStatus | string }) {
  const meta = getStatusMeta(status);
  return (
    <span
      data-testid="status-badge"
      className={`inline-flex items-center border px-2 py-0.5 text-[11px] font-mono font-medium tracking-wider rounded-sm ${meta.tokenClass}`}
    >
      {meta.label}
    </span>
  );
}
