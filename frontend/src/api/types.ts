export type UserRole = 'VIEWER' | 'ENGINEER' | 'ADMIN';

export type MachineStatus = 'NORMAL' | 'WARNING' | 'CRITICAL' | 'UNKNOWN';

export interface LoginRequest {
  username: string;
  password: string;
}

export interface AuthUser {
  id: string;
  username: string;
  full_name?: string | null;
  role: UserRole;
  is_active?: boolean;
}

export interface LoginResponse {
  access_token: string;
  token_type?: string;
  user?: AuthUser;
}

export interface MachineItem {
  id: string;
  machine_type: string;
  department: string;
  current_scenario?: string | null;
  overall_status: MachineStatus | string;
  health_score?: number | null;
  active_alerts_count?: number | null;
}

export interface MachineHealthResponse {
  machine_id: string;
  health_score: number;
  status?: MachineStatus | string;
}
