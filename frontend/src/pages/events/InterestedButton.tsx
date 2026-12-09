import OnIcon from '@mui/icons-material/Star';
import OffIcon from '@mui/icons-material/StarBorder';
import Button from '@mui/material/Button';
import FormHelperText from '@mui/material/FormHelperText';
import { useMutation } from '@tanstack/react-query';
import { Link, useLocation } from 'react-router-dom';
import { setInterested, type ClubEvent } from '../../api/events';
import { useAuthStore } from '../../datastore/authStore';
import { useRefreshEvents } from './useEvents';

/** Says you're interested in an event, to be reminded of it. */
export default function InterestedButton({ event: { id, interested, start } }: { event: ClubEvent }) {
  const loggedIn = useAuthStore((state) => state.session !== null);
  const { pathname } = useLocation();
  const refresh = useRefreshEvents();
  const change = useMutation({ mutationFn: (on: boolean) => setInterested(id, on), onSuccess: refresh });

  if (!loggedIn) {
    return (
      <Button variant="outlined" startIcon={<OffIcon />} component={Link} to="/login" state={{ from: pathname }}>
        Log in to say you're interested
      </Button>
    );
  }
  const soon = new Date(start).getTime() > Date.now();
  return (
    <>
      <Button
        variant={interested ? 'contained' : 'outlined'}
        aria-pressed={interested}
        disabled={change.isPending}
        startIcon={interested ? <OnIcon /> : <OffIcon />}
        onClick={() => change.mutate(!interested)}
      >
        {interested ? 'Interested' : "I'm interested"}
      </Button>
      {(change.error || (interested && soon)) && (
        <FormHelperText error={Boolean(change.error)} sx={{ flexBasis: '100%' }}>
          {change.error?.message ?? "You'll be reminded before it starts, and told if it changes."}
        </FormHelperText>
      )}
    </>
  );
}
