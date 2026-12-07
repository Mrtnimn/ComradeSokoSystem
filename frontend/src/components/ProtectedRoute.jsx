import { Navigate, useLocation } from 'react-router-dom';
import { useAuth } from '../context/useAuth';

export default function ProtectedRoute({ children }) {
  const { isAuthenticated, isLoading, hydrationError, retryHydration } = useAuth();
  const location = useLocation();

  if (isLoading) {
    return (
      <div className="container" style={{ paddingBlock: 'var(--space-10)' }}>
        <p role="status">Checking your session…</p>
      </div>
    );
  }

  if (hydrationError) {
    return (
      <div className="container" style={{ paddingBlock: 'var(--space-10)' }}>
        <div role="alert">
          <p>We could not verify your session because the server is unreachable.</p>
          <button type="button" className="btn btn-primary" onClick={retryHydration}>
            Retry
          </button>
        </div>
      </div>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }

  return children;
}
