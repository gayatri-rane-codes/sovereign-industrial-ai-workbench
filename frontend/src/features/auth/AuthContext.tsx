import { createContext, useCallback, useContext, useMemo, useState, type ReactNode } from 'react';
import { ApiError, createApiClient } from '../../api/client';
import type { AuthUser, LoginRequest, UserRole } from '../../api/types';

const TOKEN_STORAGE_KEY = 'sraw_access_token';
const USER_STORAGE_KEY = 'sraw_auth_user';

interface AuthContextValue {
  token: string | null;
  user: AuthUser | null;
  role: UserRole | null;
  isAuthenticated: boolean;
  login: (creds: LoginRequest) => Promise<void>;
  logout: () => void;
  api: ReturnType<typeof createApiClient>;
}

function readInitialToken(): string | null {
  try {
    return window.sessionStorage.getItem(TOKEN_STORAGE_KEY);
  } catch {
    return null;
  }
}

function readInitialUser(): AuthUser | null {
  try {
    const raw = window.sessionStorage.getItem(USER_STORAGE_KEY);
    if (!raw) return null;
    return JSON.parse(raw) as AuthUser;
  } catch {
    return null;
  }
}

const noopLogout = () => {};
const fallbackApi = createApiClient({
  baseUrl: import.meta.env.VITE_API_BASE_URL || '/api',
  getToken: () => readInitialToken(),
  onUnauthorized: noopLogout,
});

const AuthContext = createContext<AuthContextValue>({
  token: null,
  user: null,
  role: null,
  isAuthenticated: false,
  login: async () => {},
  logout: noopLogout,
  api: fallbackApi,
});

export function AuthProvider({ children }: { children: ReactNode }) {
  const [token, setToken] = useState<string | null>(() => readInitialToken());
  const [user, setUser] = useState<AuthUser | null>(() => readInitialUser());

  const logout = useCallback(() => {
    setToken(null);
    setUser(null);
    try {
      window.sessionStorage.removeItem(TOKEN_STORAGE_KEY);
      window.sessionStorage.removeItem(USER_STORAGE_KEY);
    } catch {
      // ignore storage errors
    }
  }, []);

  const api = useMemo(
    () =>
      createApiClient({
        baseUrl: import.meta.env.VITE_API_BASE_URL || '/api',
        getToken: () => token,
        onUnauthorized: logout,
      }),
    [token, logout],
  );

  const login = useCallback(
    async (creds: LoginRequest) => {
      const res = await api.login(creds);
      const nextToken = res.access_token;
      setToken(nextToken);
      try {
        window.sessionStorage.setItem(TOKEN_STORAGE_KEY, nextToken);
      } catch {
        // ignore storage errors
      }

      let profile = res.user ?? null;
      if (!profile) {
        try {
          const authedClient = createApiClient({
            baseUrl: import.meta.env.VITE_API_BASE_URL || '/api',
            getToken: () => nextToken,
            onUnauthorized: logout,
          });
          profile = await authedClient.me();
        } catch (err) {
          if (err instanceof ApiError && err.status === 401) {
            throw err;
          }
          profile = {
            id: creds.username,
            username: creds.username,
            role: 'VIEWER',
          };
        }
      }
      setUser(profile);
      try {
        window.sessionStorage.setItem(USER_STORAGE_KEY, JSON.stringify(profile));
      } catch {
        // ignore storage errors
      }
    },
    [api, logout],
  );

  const role = user?.role ?? null;

  const value = useMemo<AuthContextValue>(
    () => ({
      token,
      user,
      role,
      isAuthenticated: Boolean(token),
      login,
      logout,
      api,
    }),
    [token, user, role, login, logout, api],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  return useContext(AuthContext);
}
