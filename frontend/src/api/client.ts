import type { LoginRequest, LoginResponse, AuthUser, MachineItem, MachineHealthResponse } from './types';

export class ApiError extends Error {
  status: number;
  code: string;
  detail: unknown;

  constructor(status: number, code: string, message: string, detail?: unknown) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.code = code;
    this.detail = detail;
  }
}

export function authHeaders(token?: string | null): Record<string, string> {
  if (!token) return {};
  return { Authorization: `Bearer ${token}` };
}

export interface ClientConfig {
  baseUrl: string;
  getToken: () => string | null;
  onUnauthorized: () => void;
}

export function createApiClient(cfg: ClientConfig) {
  const base = cfg.baseUrl.replace(/\/$/, '');

  async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
    const headers = new Headers(init.headers);
    if (!headers.has('Content-Type') && init.body) {
      headers.set('Content-Type', 'application/json');
    }
    const token = cfg.getToken();
    if (token && !headers.has('Authorization')) {
      headers.set('Authorization', `Bearer ${token}`);
    }

    const res = await fetch(`${base}${path}`, { ...init, headers });
    if (res.status === 401) {
      cfg.onUnauthorized();
      throw new ApiError(401, 'UNAUTHORIZED', 'Session expired or unauthorized');
    }

    let payload: unknown = null;
    const text = await res.text();
    if (text) {
      try {
        payload = JSON.parse(text);
      } catch {
        payload = text;
      }
    }

    if (!res.ok) {
      const errObj = typeof payload === 'object' && payload !== null ? (payload as Record<string, unknown>) : null;
      const code = typeof errObj?.code === 'string' ? errObj.code : `HTTP_${res.status}`;
      const message =
        typeof errObj?.detail === 'string'
          ? errObj.detail
          : typeof errObj?.message === 'string'
            ? errObj.message
            : `Request failed with status ${res.status}`;
      throw new ApiError(res.status, code, message, payload);
    }

    return payload as T;
  }

  return {
    login: (body: LoginRequest) =>
      request<LoginResponse>('/v1/auth/login', {
        method: 'POST',
        body: JSON.stringify(body),
      }),
    me: () => request<AuthUser>('/v1/auth/me'),
    listMachines: () => request<MachineItem[]>('/v1/machines'),
    getMachineHealth: (machineId: string) =>
      request<MachineHealthResponse>(`/v1/machines/${encodeURIComponent(machineId)}/health`),
  };
}

const defaultClient = createApiClient({
  baseUrl: import.meta.env.VITE_API_BASE_URL || '/api',
  getToken: () => null,
  onUnauthorized: () => {},
});

export const fleetApi = {
  login: (body: LoginRequest) => defaultClient.login(body),
  me: () => defaultClient.me(),
  listMachines: () => defaultClient.listMachines(),
  getMachineHealth: async (machineId: string, token?: string | null): Promise<MachineHealthResponse> => {
    const base = (import.meta.env.VITE_API_BASE_URL || '/api').replace(/\/$/, '');
    const rawRes = (await fetch(`${base}/v1/machines/${encodeURIComponent(machineId)}/health`, {
      headers: authHeaders(token),
    })) as unknown as {
      ok?: boolean;
      status?: number;
      json?: () => Promise<unknown>;
      text?: () => Promise<string>;
      data?: unknown;
    };

    const status = typeof rawRes?.status === 'number' ? rawRes.status : rawRes?.ok === false ? 500 : 200;
    const isOk = typeof rawRes?.ok === 'boolean' ? rawRes.ok : status >= 200 && status < 300;
    if (!isOk) {
      throw new ApiError(status, `HTTP_${status}`, `Request failed with status ${status}`);
    }

    if (typeof rawRes?.json === 'function') {
      return (await rawRes.json()) as MachineHealthResponse;
    }
    if (typeof rawRes?.text === 'function') {
      return JSON.parse(await rawRes.text()) as MachineHealthResponse;
    }
    if (rawRes?.data !== undefined) {
      return rawRes.data as MachineHealthResponse;
    }
    return rawRes as unknown as MachineHealthResponse;
  },
};
