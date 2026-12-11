import type { UserRole } from '../api/types';

const ROLE_STYLES: Record<UserRole, string> = {
  ADMIN: 'text-status-critical border-status-critical bg-panel',
  ENGINEER: 'text-status-info border-status-info bg-panel',
  VIEWER: 'text-status-normal border-status-normal bg-panel',
};

export function RoleBadge({ role }: { role: UserRole }) {
  return (
    <span
      className={`inline-flex items-center border px-2 py-0.5 text-[11px] font-mono font-medium tracking-wider rounded-sm ${ROLE_STYLES[role]}`}
    >
      {role}
    </span>
  );
}
