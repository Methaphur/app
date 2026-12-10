import OnIcon from '@mui/icons-material/NotificationsActive';
import OffIcon from '@mui/icons-material/NotificationsNoneOutlined';
import Button from '@mui/material/Button';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { getFollow, setFollow } from '../../api/notifications';
import type { Listing } from '../../api/posts';
import { useAuthStore } from '../../datastore/authStore';

/** Whether to hear what happens to a listing. */
export default function FollowButton({ listing: { id } }: { listing: Listing }) {
  const userId = useAuthStore((state) => state.session?.user.id);
  const queryClient = useQueryClient();
  // Under "posts" because making a bid or an offer can change it.
  const queryKey = ['posts', 'listings', 'follow', userId, id];
  const { data } = useQuery({ queryKey, queryFn: () => getFollow(id), enabled: userId !== undefined });
  const follow = useMutation({
    mutationFn: (on: boolean) => setFollow(id, on),
    onSettled: () => queryClient.invalidateQueries({ queryKey }),
  });

  if (!data) return null;
  const on = follow.isPending ? follow.variables : data.on;
  return (
    <Button
      aria-pressed={on}
      startIcon={on ? <OnIcon /> : <OffIcon />}
      onClick={() => follow.mutate(!on)}
      color={follow.error ? 'error' : 'primary'}
      sx={{ alignSelf: 'start' }}
    >
      {on ? 'Following' : 'Follow'}
    </Button>
  );
}
