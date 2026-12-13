import { useParams } from 'react-router-dom';
import { ConsoleShell } from '../features/shell';

export function MachineDetailPage() {
  const { id } = useParams<{ id: string }>();
  const machineId = id ?? 'UNKNOWN';

  return (
    <ConsoleShell pageTitle={machineId} pageSubtitle="Machine Detail">
      <div className="border border-borderline bg-panel p-4 rounded-sm">
        <span className="font-mono text-xs [color:var(--color-text-secondary)]">{machineId}</span>
      </div>
    </ConsoleShell>
  );
}
