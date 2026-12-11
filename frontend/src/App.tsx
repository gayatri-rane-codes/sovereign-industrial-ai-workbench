import { Navigate, Route, Routes } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { AuthProvider, ProtectedRoute } from './features/auth';
import { FleetOverviewPage, LoginPage, MachineDetailPage } from './pages';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: false,
    },
  },
});

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route
            path="/fleet"
            element={
              <ProtectedRoute>
                <FleetOverviewPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/machines/:id"
            element={
              <ProtectedRoute>
                <MachineDetailPage />
              </ProtectedRoute>
            }
          />
          <Route path="*" element={<Navigate to="/fleet" replace />} />
        </Routes>
      </AuthProvider>
    </QueryClientProvider>
  );
}
