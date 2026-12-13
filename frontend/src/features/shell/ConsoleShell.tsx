import type { ReactNode } from 'react';
import { NavLink } from 'react-router-dom';
import { LogOut, Server } from 'lucide-react';
import { useAuth } from '../auth';
import { RoleBadge } from '../../components';

interface ConsoleShellProps {
  pageTitle: string;
  pageSubtitle?: string;
  children: ReactNode;
}

export function ConsoleShell({ pageTitle, pageSubtitle, children }: ConsoleShellProps) {
  const { user, role, logout } = useAuth();

  return (
    <div className="min-h-screen bg-canvas [color:var(--color-text-primary)] flex flex-col">
      <header className="h-12 border-b border-borderline bg-panel px-4 flex items-center justify-between gap-4 shrink-0">
        <div className="flex items-center gap-3 min-w-0">
          <span className="font-mono text-xs font-semibold tracking-wider [color:var(--color-text-primary)] truncate">
            SOVEREIGN AI WORKBENCH
          </span>
          <span className="border border-status-info text-status-info px-2 py-0.5 text-[11px] font-mono rounded-sm whitespace-nowrap">
            ON-PREMISE INFERENCE
          </span>
          <span className="border border-status-warning text-status-warning px-2 py-0.5 text-[11px] font-mono rounded-sm whitespace-nowrap">
            READ-ONLY ADVISORY - NO ACTUATOR CONTROL
          </span>
        </div>

        <div className="flex items-center gap-3 shrink-0">
          {user && (
            <span className="text-xs font-mono [color:var(--color-text-secondary)]" data-testid="topbar-user">
              {user.username}
            </span>
          )}
          {role && <RoleBadge role={role} />}
          <button
            type="button"
            onClick={logout}
            aria-label="Logout"
            className="inline-flex items-center gap-1.5 border border-borderline bg-canvas px-2.5 py-1 text-xs font-mono [color:var(--color-text-primary)] hover:border-status-info rounded-sm"
          >
            <LogOut className="h-3.5 w-3.5 text-status-info" aria-hidden="true" />
            <span>Logout</span>
          </button>
        </div>
      </header>

      <div className="flex flex-1 min-h-0">
        <aside
          aria-label="Primary Navigation"
          className="w-56 shrink-0 border-r border-borderline bg-panel p-3 flex flex-col gap-1"
        >
          <NavLink
            to="/fleet"
            className={({ isActive }) =>
              `flex items-center gap-2 px-3 py-2 text-xs font-medium rounded-sm border transition-colors ${
                isActive
                  ? 'border-status-info bg-canvas text-status-info'
                  : 'border-transparent [color:var(--color-text-secondary)] hover:bg-canvas hover:[color:var(--color-text-primary)]'
              }`
            }
          >
            <Server className="h-4 w-4 shrink-0" aria-hidden="true" />
            <span>Fleet Overview</span>
          </NavLink>
        </aside>

        <main className="flex-1 min-w-0 p-6">
          <div className="mb-5 pb-3 border-b border-borderline flex items-center justify-between gap-4">
            <div>
              <h1 className="text-lg font-semibold tracking-tight [color:var(--color-text-primary)]">{pageTitle}</h1>
              {pageSubtitle && <p className="text-xs [color:var(--color-text-muted)] mt-0.5">{pageSubtitle}</p>}
            </div>
          </div>
          {children}
        </main>
      </div>
    </div>
  );
}
