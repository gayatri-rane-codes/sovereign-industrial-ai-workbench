import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { StatusBadge } from './components/StatusBadge';
import { AuthProvider, useAuth } from './features/auth/AuthContext';
import { ProtectedRoute } from './features/auth/ProtectedRoute';
import { RoleGuard } from './features/auth/RoleGuard';
import { createApiClient } from './api/client';

function ProbeAuthAndClient() {
  const { isAuthenticated, role, api, logout } = useAuth();
  return (
    <div>
      <span data-testid="auth-state">{String(isAuthenticated)}</span>
      <span data-testid="auth-role">{role ?? 'none'}</span>
      <button
        type="button"
        onClick={() => {
          void api.listMachines().catch(() => {});
        }}
      >
        Call Protected API
      </button>
      <button type="button" onClick={logout}>
        Logout
      </button>
    </div>
  );
}

describe('Day 6 guards, badge, and 401 handling', () => {
  afterEach(() => {
    vi.restoreAllMocks();
    window.sessionStorage.clear();
  });

  it('ProtectedRoute redirects unauthenticated users', () => {
    render(
      <MemoryRouter initialEntries={['/fleet']}>
        <AuthProvider>
          <Routes>
            <Route path="/login" element={<div>Login View</div>} />
            <Route
              path="/fleet"
              element={
                <ProtectedRoute>
                  <div>Fleet Secret</div>
                </ProtectedRoute>
              }
            />
          </Routes>
        </AuthProvider>
      </MemoryRouter>,
    );

    expect(screen.getByText('Login View')).toBeInTheDocument();
    expect(screen.queryByText('Fleet Secret')).not.toBeInTheDocument();
  });

  it('RoleGuard hides content for insufficient role', async () => {
    window.sessionStorage.setItem('sraw_access_token', 'tok-viewer');
    window.sessionStorage.setItem(
      'sraw_auth_user',
      JSON.stringify({ username: 'viewer1', role: 'VIEWER', assigned_machines: [] }),
    );

    const fetchMock = vi.fn().mockResolvedValue(
      new Response(
        JSON.stringify({ username: 'viewer1', role: 'VIEWER', assigned_machines: [] }),
        { status: 200, headers: { 'Content-Type': 'application/json' } },
      ),
    );
    vi.stubGlobal('fetch', fetchMock);

    render(
      <MemoryRouter initialEntries={['/']}>
        <AuthProvider>
          <RoleGuard allowedRoles={['ADMIN', 'ENGINEER']} fallback={<div>Restricted</div>}>
            <div>Admin Controls</div>
          </RoleGuard>
        </AuthProvider>
      </MemoryRouter>,
    );

    await waitFor(() => {
      expect(screen.getByText('Restricted')).toBeInTheDocument();
    });
    expect(screen.queryByText('Admin Controls')).not.toBeInTheDocument();
  });

  it('StatusBadge label and class per status', () => {
    const { rerender } = render(<StatusBadge status="NORMAL" />);
    let badge = screen.getByTestId('status-badge');
    expect(badge).toHaveTextContent('NORMAL');
    expect(badge.className).toContain('text-status-normal');

    rerender(<StatusBadge status="WARNING" />);
    badge = screen.getByTestId('status-badge');
    expect(badge).toHaveTextContent('WARNING');
    expect(badge.className).toContain('text-status-warning');

    rerender(<StatusBadge status="CRITICAL" />);
    badge = screen.getByTestId('status-badge');
    expect(badge).toHaveTextContent('CRITICAL');
    expect(badge.className).toContain('text-status-critical');
  });

  it('API client logs out on 401', async () => {
    const onUnauthorized = vi.fn();
    const client = createApiClient({
      baseUrl: '/api',
      getToken: () => 'expired-token',
      onUnauthorized,
    });

    vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      new Response(JSON.stringify({ detail: 'Unauthorized' }), {
        status: 401,
        headers: { 'Content-Type': 'application/json' },
      }),
    );

    await expect(client.getMachineHealth('CNC-001')).rejects.toMatchObject({ status: 401 });
    expect(onUnauthorized).toHaveBeenCalledTimes(1);
  });

  it('AuthProvider clears session when API returns 401', async () => {
    window.sessionStorage.setItem('sraw_access_token', 'tok-eng');
    window.sessionStorage.setItem(
      'sraw_auth_user',
      JSON.stringify({ username: 'eng1', role: 'ENGINEER', assigned_machines: ['CNC-001'] }),
    );

    const fetchMock = vi.fn().mockImplementation((input: RequestInfo | URL) => {
      const url = String(input);
      if (url.includes('/v1/auth/me')) {
        return Promise.resolve(
          new Response(
            JSON.stringify({ username: 'eng1', role: 'ENGINEER', assigned_machines: ['CNC-001'] }),
            { status: 200, headers: { 'Content-Type': 'application/json' } },
          ),
        );
      }
      return Promise.resolve(
        new Response(JSON.stringify({ detail: 'Token expired' }), {
          status: 401,
          headers: { 'Content-Type': 'application/json' },
        }),
      );
    });
    vi.stubGlobal('fetch', fetchMock);

    render(
      <MemoryRouter initialEntries={['/']}>
        <AuthProvider>
          <ProbeAuthAndClient />
        </AuthProvider>
      </MemoryRouter>,
    );

    await waitFor(() => {
      expect(screen.getByTestId('auth-state')).toHaveTextContent('true');
    });

    fireEvent.click(screen.getByRole('button', { name: 'Call Protected API' }));

    await waitFor(() => {
      expect(screen.getByTestId('auth-state')).toHaveTextContent('false');
    });
    expect(window.sessionStorage.getItem('sraw_access_token')).toBeNull();
  });
});
