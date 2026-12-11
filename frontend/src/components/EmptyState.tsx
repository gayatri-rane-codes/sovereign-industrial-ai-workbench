import { Inbox } from 'lucide-react';

export function EmptyState({ title, description }: { title: string; description: string }) {
  return (
    <div className="flex flex-col items-center justify-center py-12 px-4 text-center border border-dashed border-borderline rounded-sm">
      <Inbox className="h-6 w-6 text-status-info mb-2" aria-hidden="true" />
      <p className="text-sm font-medium text-slate-200">{title}</p>
      <p className="text-xs text-slate-400 mt-1 max-w-md">{description}</p>
    </div>
  );
}
