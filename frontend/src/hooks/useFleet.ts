import { useQuery } from '@tanstack/react-query';
import { useAuth } from '../features/auth';
import type { MachineItem } from '../api/types';

const DEFAULT_POLL_MS = 5000;

export function useFleet() {
  const { api, isAuthenticated } = useAuth();
  const configured = Number(import.meta.env.VITE_FLEET_POLL_INTERVAL_MS);
  const pollInterval = Number.isFinite(configured) && configured > 0 ? configured : DEFAULT_POLL_MS;

  return useQuery<MachineItem[]>({
    queryKey: ['fleet', 'machines'],
    queryFn: () => api.listMachines(),
    enabled: isAuthenticated,
    refetchInterval: pollInterval,
  });
}
