import { useState, type FormEvent } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { ShieldCheck } from 'lucide-react';
import { ApiError } from '../api/client';
import { useAuth } from '../features/auth';
import { Panel, Spinner } from '../components';

export function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const redirectTo = (location.state as { from?: string } | null)?.from || '/fleet';

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setErrorMessage(null);
    setSubmitting(true);
    try {
      await login({ username, password });
      navigate(redirectTo, { replace: true });
    } catch (err) {
      if (err instanceof ApiError && err.status === 429) {
        setErrorMessage(`Too many sign-in attempts (429 lockout): ${err.message}`);
      } else if (err instanceof Error) {
        setErrorMessage(err.message);
      } else {
        setErrorMessage('Authentication failed');
      }
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="min-h-screen bg-canvas [color:var(--color-text-primary)] flex items-center justify-center p-6">
      <div className="w-full max-w-md">
        <Panel
          title="Operator Sign In"
          subtitle="Sovereign Industrial AI Workbench"
          actions={<ShieldCheck className="h-4 w-4 text-status-info" aria-hidden="true" />}
        >
          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label htmlFor="username" className="block text-xs font-mono [color:var(--color-text-secondary)] mb-1">
                Username
              </label>
              <input
                id="username"
                name="username"
                type="text"
                autoComplete="username"
                required
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                className="w-full border border-borderline bg-canvas px-3 py-2 text-xs font-mono [color:var(--color-text-primary)] rounded-sm focus:border-status-info"
              />
            </div>

            <div>
              <label htmlFor="password" className="block text-xs font-mono [color:var(--color-text-secondary)] mb-1">
                Password
              </label>
              <input
                id="password"
                name="password"
                type="password"
                autoComplete="current-password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full border border-borderline bg-canvas px-3 py-2 text-xs font-mono [color:var(--color-text-primary)] rounded-sm focus:border-status-info"
              />
            </div>

            {errorMessage && (
              <div
                role="alert"
                className="border border-status-critical bg-canvas px-3 py-2 text-xs font-mono text-status-critical rounded-sm"
              >
                {errorMessage}
              </div>
            )}

            <button
              type="submit"
              disabled={submitting}
              className="w-full border border-status-info bg-canvas px-4 py-2 text-xs font-mono font-medium text-status-info hover:bg-panel disabled:opacity-50 rounded-sm"
            >
              {submitting ? <Spinner label="Authenticating" /> : 'Sign In'}
            </button>
          </form>
        </Panel>
      </div>
    </div>
  );
}
