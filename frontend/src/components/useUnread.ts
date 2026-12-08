import { useQuery } from '@tanstack/react-query';
import { getUnread } from '../api/notifications';
import { useAuthStore } from '../datastore/authStore';

/** How many notifications you haven't read. */
export function useUnread() {
  const userId = useAuthStore((state) => state.session?.user.id);
  const { data } = useQuery({
    queryKey: ['notifications', 'unread', userId],
    queryFn: getUnread,
    enabled: userId !== undefined,
    refetchInterval: 60_000,
    retry: false,
  });
  return userId === undefined ? 0 : data?.count ?? 0;
}
