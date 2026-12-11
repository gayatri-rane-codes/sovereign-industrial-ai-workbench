import { QueryClient } from "@tanstack/react-query";

const API_BASE = (import.meta.env.VITE_API_BASE_URL as string | undefined)?.replace(/\/$/, "") || "";

export interface MachineHealthResponse {
  machine_id: string;
  health_score: number;
  status?: string;
  scenario?: string | null;
  updated_at?: string;
}

export interface ScenarioInjectionRequest {
  scenario: string;
}

export interface LoginRequest {
  username: string;
  password: string;
}

export interface LoginResponse {
  access_token: string;
  token_type?: string;
}

export class ApiError extends Error {
  status: number;
  detail: unknown;

  constructor(status: number, detail: unknown, message?: string) {
    super(message ?? `API request failed with status ${status}`);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
  }
}

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
  });

  const text = await response.text();
  let parsed: unknown = null;
  if (text) {
    try {
      parsed = JSON.parse(text);
    } catch {
      parsed = text;
    }
  }

  if (!response.ok) {
    throw new ApiError(response.status, parsed);
  }

  return parsed as T;
}

export function authHeaders(token?: string): Record<string, string> {
  return token ? { Authorization: `Bearer ${token}` } : {};
}

export const authApi = {
  login(payload: LoginRequest): Promise<LoginResponse> {
    return requestJson<LoginResponse>("/api/v1/auth/login", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
};

export const fleetApi = {
  getMachineHealth(machineId: string, token?: string): Promise<MachineHealthResponse> {
    return requestJson<MachineHealthResponse>(
      `/api/v1/machines/${encodeURIComponent(machineId)}/health`,
      { headers: authHeaders(token) }
    );
  },

  injectScenario(
    machineId: string,
    payload: ScenarioInjectionRequest,
    token?: string
  ): Promise<MachineHealthResponse> {
    return requestJson<MachineHealthResponse>(
      `/api/v1/machines/${encodeURIComponent(machineId)}/scenario`,
      {
        method: "POST",
        headers: authHeaders(token),
        body: JSON.stringify(payload),
      }
    );
  },
};

export function createConsoleQueryClient(): QueryClient {
  return new QueryClient({
    defaultOptions: {
      queries: {
        staleTime: 10_000,
        retry: 1,
        refetchOnWindowFocus: false,
      },
    },
  });
}
