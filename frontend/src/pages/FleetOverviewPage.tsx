import { useMemo } from 'react';
import { useNavigate } from 'react-router-dom';
import { useFleet } from '../hooks';
import type { MachineItem } from '../api/types';
import { formatTimestampMonospace } from '../lib/format';
import { ConsoleShell } from '../features/shell';
import { DataTable, EmptyState, ErrorState, Panel, Spinner, StatusBadge, type Column } from '../components';

export function FleetOverviewPage() {
  const navigate = useNavigate();
  const { data, isLoading, isError, error, dataUpdatedAt, refetch } = useFleet();

  const columns = useMemo<Column<MachineItem>[]>(
    () => [
      {
        key: 'id',
        header: 'Machine ID',
        render: (row) => <span className="font-mono font-medium [color:var(--color-text-primary)]">{row.id}</span>,
      },
      {
        key: 'type',
        header: 'Type',
        render: (row) => <span className="font-mono [color:var(--color-text-secondary)]">{row.machine_type}</span>,
      },
      {
        key: 'department',
        header: 'Department',
        render: (row) => <span className="[color:var(--color-text-secondary)]">{row.department}</span>,
      },
      {
        key: 'scenario',
        header: 'Current Scenario',
        render: (row) => (
          <span className="font-mono [color:var(--color-text-secondary)]">{row.current_scenario || 'NOMINAL'}</span>
        ),
      },
      {
        key: 'status',
        header: 'Overall Status',
        render: (row) => <StatusBadge status={row.overall_status} />,
      },
      {
        key: 'health',
        header: 'Health Score',
        align: 'right',
        render: (row) => (
          <span className="font-mono tabular-nums [color:var(--color-text-primary)]">
            {row.health_score !== undefined && row.health_score !== null ? row.health_score : '--'}
          </span>
        ),
      },
      {
        key: 'alerts',
        header: 'Active Alerts',
        align: 'right',
        render: (row) => (
          <span className="font-mono tabular-nums [color:var(--color-text-primary)]">
            {row.active_alerts_count ?? 0}
          </span>
        ),
      },
    ],
    [],
  );

  const lastUpdatedText = dataUpdatedAt ? formatTimestampMonospace(dataUpdatedAt) : '--:--:--';

  return (
    <ConsoleShell
      pageTitle="Fleet Overview"
      pageSubtitle="Live status across accessible industrial machines (5s polling)"
    >
      <Panel
        title="Accessible Machines"
        subtitle="Select a machine row to inspect machine detail"
        actions={
          <span className="text-xs font-mono [color:var(--color-text-muted)]" data-testid="last-updated">
            Last Updated: {lastUpdatedText}
          </span>
        }
      >
        {isLoading && <Spinner label="Loading fleet machines" />}

        {isError && (
          <ErrorState
            message={error instanceof Error ? error.message : 'Unable to load fleet machines'}
            onRetry={() => refetch()}
          />
        )}

        {!isLoading && !isError && (!data || data.length === 0) && (
          <EmptyState
            title="No Accessible Machines"
            description="No industrial machines are currently assigned to your account."
          />
        )}

        {!isLoading && !isError && data && data.length > 0 && (
          <DataTable
            columns={columns}
            rows={data}
            rowKey={(row) => row.id}
            onRowClick={(row) => navigate(`/machines/${encodeURIComponent(row.id)}`)}
            caption="Fleet machines overview table"
          />
        )}
      </Panel>
    </ConsoleShell>
  );
}
