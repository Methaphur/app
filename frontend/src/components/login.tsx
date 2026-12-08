import { Navigate, Outlet, useLocation, useNavigate } from 'react-router-dom';
import { useAuthStore } from '../datastore/authStore';

/** Pages inside this need an account. Logging in leads back to them. */
export function RequireLogin() {
  const location = useLocation();
  const loggedIn = useAuthStore((state) => state.session !== null);
  return loggedIn ? <Outlet /> : <Navigate to="/login" state={{ from: location.pathname }} replace />;
}

// eslint-disable-next-line react-refresh/only-export-components
export function useAfterLogin() {
  const navigate = useNavigate();
  const { state } = useLocation();
  return () => navigate(state?.from ?? '/more', { replace: true });
}
