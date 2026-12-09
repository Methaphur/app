import CalendarIcon from '@mui/icons-material/EventOutlined';
import DownloadIcon from '@mui/icons-material/FileDownloadOutlined';
import OpenIcon from '@mui/icons-material/OpenInNew';
import Alert from '@mui/material/Alert';
import Box from '@mui/material/Box';
import Button from '@mui/material/Button';
import FormControlLabel from '@mui/material/FormControlLabel';
import Link from '@mui/material/Link';
import Radio from '@mui/material/Radio';
import RadioGroup from '@mui/material/RadioGroup';
import Skeleton from '@mui/material/Skeleton';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import { useMutation } from '@tanstack/react-query';
import { Fragment, useState } from 'react';
import { Link as RouterLink, useParams } from 'react-router-dom';
import { serverUrl } from '../../api/client';
import { changeEvent, eventCalendarUrl, googleCalendarUrl, REPEATS, whereOf, type ClubEvent } from '../../api/events';
import { formatDay } from '../../api/posts';
import BackLink from '../../components/BackLink';
import ConfirmDialog from '../../components/ConfirmDialog';
import LoadError from '../../components/LoadError';
import { formatWhen } from '../../utils/dates';
import InterestedButton from './InterestedButton';
import { useEvent, useRefreshEvents } from './useEvents';

export default function EventPage() {
  const id = Number(useParams().id);
  const { event, error, refetch } = useEvent(id);
  return (
    <Stack spacing={2.5}>
      <BackLink to="/events">Events</BackLink>
      {error && <LoadError message={error} onRetry={refetch} />}
      {!event && !error && <Skeleton variant="rounded" height={320} />}
      {event && <EventView event={event} />}
    </Stack>
  );
}

function EventView({ event }: { event: ClubEvent }) {
  const over = new Date(event.end).getTime() <= Date.now();
  const facts: Record<string, string> = {
    When: formatWhen(event.start, event.end),
    Where: whereOf(event),
    Kind: event.category,
    ...(event.series && { Repeats: `${REPEATS[event.series.repeat]} until ${formatDay(event.series.until)}` }),
    ...(event.interest_count > 0 && { Interested: event.interest_count === 1 ? '1 person' : `${event.interest_count} people` }),
  };
  return (
    <>
      {event.hidden && <Alert severity="warning">A moderator has hidden this, so only the club's managers can see it.</Alert>}
      {event.cancelled && <Alert severity="error">This has been cancelled.</Alert>}
      {over && !event.cancelled && <Alert severity="info">This is over.</Alert>}
      {event.poster && (
        <Box
          component="img"
          src={serverUrl(event.poster)}
          alt={`Poster for ${event.title}`}
          sx={{ width: '100%', maxHeight: '60vh', objectFit: 'contain', borderRadius: 1, bgcolor: 'action.hover' }}
        />
      )}
      <div>
        <Typography variant="h1" sx={{ overflowWrap: 'anywhere' }}>{event.title}</Typography>
        <Link component={RouterLink} to={`/events/clubs/${event.club}`} variant="body1" sx={{ fontWeight: 600 }}>
          {event.club_name}
        </Link>
      </div>
      <Box component="dl" sx={{ m: 0, display: 'grid', gridTemplateColumns: 'auto 1fr', columnGap: 3, rowGap: 0.5 }}>
        {Object.entries(facts).map(([name, value]) => (
          <Fragment key={name}>
            <Typography component="dt" color="text.secondary">{name}</Typography>
            <Typography component="dd" sx={{ m: 0, overflowWrap: 'anywhere' }}>{value}</Typography>
          </Fragment>
        ))}
      </Box>
      {event.description && <Typography sx={{ whiteSpace: 'pre-wrap', overflowWrap: 'anywhere' }}>{event.description}</Typography>}

      <Stack direction="row" useFlexGap sx={{ gap: 1, flexWrap: 'wrap' }}>
        {event.link && (
          <Button variant="contained" component="a" href={event.link} target="_blank" rel="noreferrer" endIcon={<OpenIcon />}>
            Register or find out more
          </Button>
        )}
        {!over && !event.cancelled && <InterestedButton event={event} />}
      </Stack>

      {!over && !event.cancelled && (
        <Stack spacing={1}>
          <Typography variant="h2">Add it to your calendar</Typography>
          <Stack direction="row" useFlexGap sx={{ gap: 1, flexWrap: 'wrap' }}>
            <Button variant="outlined" component="a" href={googleCalendarUrl(event)} target="_blank" rel="noreferrer" startIcon={<CalendarIcon />}>
              Google Calendar
            </Button>
            <Button variant="outlined" component="a" href={eventCalendarUrl(event.id)} download startIcon={<DownloadIcon />}>
              Other calendar apps
            </Button>
          </Stack>
        </Stack>
      )}

      {event.manages && !over && <ManagerActions event={event} />}
    </>
  );
}

function ManagerActions({ event }: { event: ClubEvent }) {
  const refresh = useRefreshEvents();
  const [confirming, setConfirming] = useState(false);
  const [rest, setRest] = useState(false);
  const cancel = useMutation({
    mutationFn: () => changeEvent(event.id, { cancelled: !event.cancelled }, rest),
    onSuccess: async () => {
      await refresh();
      setConfirming(false);
    },
  });

  return (
    <Stack spacing={1.5}>
      <Typography variant="h2">You manage {event.club_name}</Typography>
      <Stack direction="row" useFlexGap sx={{ gap: 1, flexWrap: 'wrap' }}>
        <Button variant="outlined" component={RouterLink} to={`/events/${event.id}/edit`}>Edit</Button>
        <Button variant="outlined" color={event.cancelled ? 'primary' : 'error'} onClick={() => setConfirming(true)}>
          {event.cancelled ? "It's back on" : 'Cancel the event'}
        </Button>
      </Stack>
      <ConfirmDialog
        open={confirming}
        title={event.cancelled ? 'Put it back on?' : 'Cancel this event?'}
        confirmLabel={event.cancelled ? 'Put it back on' : 'Cancel the event'}
        closeLabel={event.cancelled ? 'Leave it cancelled' : 'Keep it'}
        dangerous={!event.cancelled}
        busy={cancel.isPending}
        error={cancel.error?.message}
        onConfirm={() => cancel.mutate()}
        onClose={() => setConfirming(false)}
      >
        <Stack spacing={1}>
          {event.series && (
            <RadioGroup value={rest ? 'rest' : 'one'} onChange={(_, value) => setRest(value === 'rest')}>
              <FormControlLabel value="one" control={<Radio />} label="Only this one" />
              <FormControlLabel value="rest" control={<Radio />} label="This one and the rest of the series" />
            </RadioGroup>
          )}
          <Typography>Subscribers and those interested will be told.</Typography>
        </Stack>
      </ConfirmDialog>
    </Stack>
  );
}
