// @vitest-environment jsdom
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import App from './App';
import { RoleGuard } from './features/auth';
import { StatusBadge } from './components';
import { createApiClient } from './api/client';

describe('Day 6 Console Suite', () => {
  beforeEach(() => {
    window.sessionStorage.clear();
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    vi.restoreAllMocks();
  });

  it('redirects unauthenticated users from /fleet to login', () => {
    render(
      <MemoryRouter initialEntries={['/fleet']}>
        <App />
      </MemoryRouter>,
    );
    expect(screen.getByText('Operator Sign In')).toBeInTheDocument();
  });

  it('hides content for insufficient role in RoleGuard', () => {
    window.sessionStorage.setItem('sraw_access_token', 'tok');
    window.sessionStorage.setItem(
      'sraw_auth_user',
      JSON.stringify({ id: '1', username: 'viewer1', role: 'VIEWER' }),
    );
    render(
      <MemoryRouter>
        <RoleGuard allowedRoles={['ADMIN']}>
          <div>Admin Only Action</div>
        </RoleGuard>
      </MemoryRouter>,
    );
    expect(screen.queryByText('Admin Only Action')).not.toBeInTheDocument();
  });

  it('renders StatusBadge label and token class for each status', () => {
    const statuses: Array<'NORMAL' | 'WARNING' | 'CRITICAL' | 'UNKNOWN'> = [
      'NORMAL',
      'WARNING',
      'CRITICAL',
      'UNKNOWN',
    ];
    for (const st of statuses) {
      const { unmount } = render(<StatusBadge status={st} />);
      const badge = screen.getByTestId('status-badge');
      expect(badge).toHaveTextContent(st);
      expect(badge.className).toContain('text-status-');
      unmount();
    }
  });

  it('logs out via onUnauthorized when API returns 401', async () => {
    const onUnauthorized = vi.fn();
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(new Response(JSON.stringify({ detail: 'Unauthorized' }), { status: 401 })),
    );
    const client = createApiClient({
      baseUrl: '/api',
      getToken: () => 'expired-token',
      onUnauthorized,
    });
    await expect(client.listMachines()).rejects.toThrow();
    expect(onUnauthorized).toHaveBeenCalledTimes(1);
  });

  it('shows persistent top-bar badges and renders fleet rows after login', async () => {
    const fetchMock = vi.fn((input: RequestInfo | URL) => {
      const url = String(input);
      if (url.endsWith('/v1/auth/login')) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              access_token: 'jwt-123',
              user: { id: 'u1', username: 'eng1', role: 'ENGINEER' },
            }),
            { status: 200 },
          ),
        );
      }
      if (url.endsWith('/v1/machines')) {
        return Promise.resolve(
          new Response(
            JSON.stringify([
              {
                id: 'CNC-001',
                machine_type: 'MILL',
                department: 'LINE-A',
                current_scenario: 'NOMINAL',
                overall_status: 'NORMAL',
                health_score: 98,
                active_alerts_count: 0,
              },
            ]),
            { status: 200 },
          ),
        );
      }
      return Promise.resolve(new Response('{}', { status: 200 }));
    });
    vi.stubGlobal('fetch', fetchMock);

    render(
      <MemoryRouter initialEntries={['/login']}>
        <App />
      </MemoryRouter>,
    );
    fireEvent.change(screen.getByLabelText('Username'), { target: { value: 'eng1' } });
    fireEvent.change(screen.getByLabelText('Password'), { target: { value: 'secret' } });
    fireEvent.click(screen.getByRole('button', { name: 'Sign In' }));

    await waitFor(() => {
      expect(screen.getByText('CNC-001')).toBeInTheDocument();
    });
    expect(screen.getByText('ON-PREMISE INFERENCE')).toBeInTheDocument();
    expect(screen.getByText('READ-ONLY ADVISORY - NO ACTUATOR CONTROL')).toBeInTheDocument();
  });
});
