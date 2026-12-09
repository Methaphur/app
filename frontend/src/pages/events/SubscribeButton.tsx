import OnIcon from '@mui/icons-material/NotificationsActive';
import OffIcon from '@mui/icons-material/NotificationsNoneOutlined';
import Button from '@mui/material/Button';
import { useMutation } from '@tanstack/react-query';
import { Link, useLocation } from 'react-router-dom';
import { setSubscribed, type Club } from '../../api/events';
import { useAuthStore } from '../../datastore/authStore';
import { useRefreshEvents } from './useEvents';

/** Subscribes to a club, to hear of its events. */
export default function SubscribeButton({ club: { id, subscribed }, size }: { club: Club; size?: 'small' }) {
  const loggedIn = useAuthStore((state) => state.session !== null);
  const { pathname } = useLocation();
  const refresh = useRefreshEvents();
  const change = useMutation({ mutationFn: (on: boolean) => setSubscribed(id, on), onSuccess: refresh });

  if (!loggedIn) {
    return (
      <Button size={size} variant="outlined" startIcon={<OffIcon />} component={Link} to="/login" state={{ from: pathname }}>
        Log in to subscribe
      </Button>
    );
  }
  return (
    <Button
      size={size}
      variant={subscribed ? 'contained' : 'outlined'}
      aria-pressed={subscribed}
      disabled={change.isPending}
      startIcon={subscribed ? <OnIcon /> : <OffIcon />}
      onClick={() => change.mutate(!subscribed)}
      // There's seldom room for more. It only fails if the server can't be reached.
      title={change.error?.message}
      sx={{ flexShrink: 0 }}
    >
      {subscribed ? 'Subscribed' : 'Subscribe'}
    </Button>
  );
}
