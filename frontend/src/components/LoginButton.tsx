import Button from '@mui/material/Button';
import type { ReactNode } from 'react';
import { Link, useLocation } from 'react-router-dom';

/** Logging in leads back to the same page. */
export default function LoginButton({ children }: { children: ReactNode }) {
  const { pathname } = useLocation();
  return <Button variant="contained" component={Link} to="/login" state={{ from: pathname }}>{children}</Button>;
}
