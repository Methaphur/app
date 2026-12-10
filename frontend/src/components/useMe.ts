import { useQuery } from '@tanstack/react-query';
import { getMe } from '../api/auth';
import { useAuthStore } from '../datastore/authStore';

/** The logged-in user's details, with their batch and school. Undefined when logged out. */
export function useMe() {
  const id = useAuthStore((state) => state.session?.user.id);
  return useQuery({ queryKey: ['me', id], queryFn: getMe, enabled: id !== undefined });
}
