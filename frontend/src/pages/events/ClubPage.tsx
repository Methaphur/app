import CopyIcon from '@mui/icons-material/ContentCopy';
import DownloadIcon from '@mui/icons-material/FileDownloadOutlined';
import SyncIcon from '@mui/icons-material/Sync';
import Alert from '@mui/material/Alert';
import Avatar from '@mui/material/Avatar';
import Button from '@mui/material/Button';
import List from '@mui/material/List';
import Paper from '@mui/material/Paper';
import Skeleton from '@mui/material/Skeleton';
import Stack from '@mui/material/Stack';
import TextField from '@mui/material/TextField';
import Typography from '@mui/material/Typography';
import { useRef, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { serverUrl } from '../../api/client';
import { clubCalendarUrl, clubWebcalUrl, type Club } from '../../api/events';
import BackLink from '../../components/BackLink';
import LoadError from '../../components/LoadError';
import PostResults from '../../components/posts/PostResults';
import EventRow from './EventRow';
import SubscribeButton from './SubscribeButton';
import { useClub, useEventList } from './useEvents';

export default function ClubPage() {
  const id = Number(useParams().id);
  const { club, error, refetch } = useClub(id);
  return (
    <Stack spacing={2.5}>
      <BackLink to="/events/clubs">Clubs</BackLink>
      {error && <LoadError message={error} onRetry={refetch} />}
      {!club && !error && <Skeleton variant="rounded" height={320} />}
      {club && <ClubView club={club} />}
    </Stack>
  );
}

function ClubView({ club }: { club: Club }) {
  const [past, setPast] = useState(false);
  return (
    <>
      {club.hidden && <Alert severity="warning">A moderator has hidden this club, so only its managers can see it.</Alert>}
      <Stack direction="row" spacing={2} sx={{ alignItems: 'center' }}>
        <Avatar src={club.logo ? serverUrl(club.logo) : undefined} alt="" sx={{ width: 64, height: 64, fontSize: 28 }}>
          {club.name[0]}
        </Avatar>
        <div>
          <Typography variant="h1" sx={{ overflowWrap: 'anywhere' }}>{club.name}</Typography>
          <Typography color="text.secondary">
            {club.subscribers === 1 ? '1 subscriber' : `${club.subscribers} subscribers`}
          </Typography>
        </div>
      </Stack>
      {club.about && <Typography sx={{ whiteSpace: 'pre-wrap', overflowWrap: 'anywhere' }}>{club.about}</Typography>}
      <Stack direction="row" useFlexGap sx={{ gap: 1, flexWrap: 'wrap' }}>
        <SubscribeButton club={club} />
        {club.manages && (
          <>
            <Button variant="outlined" component={Link} to="/events/new">New event</Button>
            <Button variant="outlined" component={Link} to={`/events/clubs/${club.id}/edit`}>Edit</Button>
          </>
        )}
      </Stack>

      <Stack spacing={1}>
        <Typography variant="h2">{past ? 'Past events' : 'Coming up'}</Typography>
        <ClubEvents club={club.id} past={past} />
        <Button size="small" onClick={() => setPast(!past)} sx={{ alignSelf: 'start' }}>
          {past ? "Show what's coming up" : 'Show past events'}
        </Button>
      </Stack>

      <Feed club={club} />
    </>
  );
}

function ClubEvents({ club, past }: { club: number; past: boolean }) {
  const query = useEventList({ club: String(club), past: past ? '1' : '' });
  return (
    <PostResults query={query} filtered={past}>
      {(events) => (
        <Paper variant="outlined" sx={{ overflow: 'hidden' }}>
          <List disablePadding>
            {events.map((event, index) => <EventRow key={event.id} event={event} hideClub divider={index < events.length - 1} />)}
          </List>
        </Paper>
      )}
    </PostResults>
  );
}

/** Ways to get all of a club's events into a calendar app. */
function Feed({ club }: { club: Club }) {
  const url = clubCalendarUrl(club.id);
  const input = useRef<HTMLInputElement>(null);
  const [copied, setCopied] = useState(false);

  const copy = async () => {
    // Browsers only allow the newer way on HTTPS.
    try {
      await navigator.clipboard.writeText(url);
    } catch {
      input.current?.select();
      document.execCommand('copy');
    }
    setCopied(true);
  };

  return (
    <Paper variant="outlined" component="section" sx={{ p: 2 }}>
      <Stack spacing={1.5}>
        <Typography variant="h2">Add all its events to your calendar</Typography>
        <Typography variant="body2" color="text.secondary">
          On Android, the free app ICSx⁵ keeps them in your phone's calendar, Google Calendar's app included, and
          updates them while you're on campus Wi-Fi. Google can't subscribe to it itself, as this server is only on
          the NISER network. You can also download the file and import it, but that copy won't change when the club's
          events do.
        </Typography>
        <TextField
          size="small"
          label="Calendar link"
          value={url}
          inputRef={input}
          onFocus={(event) => event.target.select()}
          slotProps={{ htmlInput: { readOnly: true } }}
        />
        <Stack direction="row" useFlexGap sx={{ gap: 1, flexWrap: 'wrap' }}>
          <Button variant="outlined" component="a" href={clubWebcalUrl(club.id)} startIcon={<SyncIcon />}>Subscribe</Button>
          <Button variant="outlined" onClick={copy} startIcon={<CopyIcon />}>{copied ? 'Copied' : 'Copy the link'}</Button>
          <Button variant="outlined" component="a" href={url} download startIcon={<DownloadIcon />}>Download</Button>
        </Stack>
      </Stack>
    </Paper>
  );
}
