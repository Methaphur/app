import { Navigate, Outlet, useLocation } from 'react-router-dom';
import { useAuthStore } from '../datastore/authStore';
import { useLeave } from '../navigation/navStore';

const AUTH_PAGES = ['/login', '/signup', '/reset'];

/** Pages inside this need an account. Logging in leads back to them. */
export function RequireLogin() {
  const location = useLocation();
  const loggedIn = useAuthStore((state) => state.session !== null);
  return loggedIn ? <Outlet /> : <Navigate to="/login" state={{ from: location.pathname }} replace />;
}

// eslint-disable-next-line react-refresh/only-export-components
export function useAfterLogin() {
  const leave = useLeave();
  const { state } = useLocation();
  // Going back past the login pages, so that going back later doesn't lead to them.
  return () => leave((pathname) => AUTH_PAGES.includes(pathname), state?.from ?? '/more');
}
