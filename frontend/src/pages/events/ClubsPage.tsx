import SearchIcon from '@mui/icons-material/Search';
import Avatar from '@mui/material/Avatar';
import InputAdornment from '@mui/material/InputAdornment';
import List from '@mui/material/List';
import ListItem from '@mui/material/ListItem';
import ListItemAvatar from '@mui/material/ListItemAvatar';
import ListItemButton from '@mui/material/ListItemButton';
import ListItemText from '@mui/material/ListItemText';
import Paper from '@mui/material/Paper';
import Skeleton from '@mui/material/Skeleton';
import Stack from '@mui/material/Stack';
import TextField from '@mui/material/TextField';
import Typography from '@mui/material/Typography';
import { Link } from 'react-router-dom';
import { serverUrl } from '../../api/client';
import type { Club } from '../../api/events';
import BackLink from '../../components/BackLink';
import LoadError from '../../components/LoadError';
import { FilterChip } from '../../components/posts/PostFilters';
import { useFilters } from '../../components/posts/usePosts';
import { useAuthStore } from '../../datastore/authStore';
import SubscribeButton from './SubscribeButton';
import { useClubs } from './useEvents';

export default function ClubsPage() {
  const [filters, change] = useFilters(['q', 'subscribed']);
  const clubs = useClubs(filters);
  const loggedIn = useAuthStore((state) => state.session !== null);

  return (
    <Stack spacing={2.5}>
      <BackLink to="/events">Events</BackLink>
      <div>
        <Typography variant="h1">Clubs</Typography>
        <Typography color="text.secondary">Subscribe to hear about a club's events</Typography>
      </div>
      <TextField
        fullWidth
        type="search"
        placeholder="Search"
        value={filters.q}
        onChange={(event) => change({ q: event.target.value })}
        slotProps={{
          htmlInput: { 'aria-label': 'Search', maxLength: 100 },
          input: { startAdornment: <InputAdornment position="start"><SearchIcon /></InputAdornment> },
        }}
      />
      {loggedIn && (
        <Stack direction="row">
          <FilterChip label="Subscribed" selected={Boolean(filters.subscribed)} onClick={() => change({ subscribed: filters.subscribed ? '' : '1' })} />
        </Stack>
      )}
      {clubs.error && <LoadError message={clubs.error.message} onRetry={() => clubs.refetch()} />}
      {!clubs.data && !clubs.error && <Skeleton variant="rounded" height={320} />}
      {clubs.data && clubs.data.length === 0 && (
        <Typography color="text.secondary">{Object.values(filters).some(Boolean) ? 'Nothing matches that.' : 'No clubs yet.'}</Typography>
      )}
      {clubs.data && clubs.data.length > 0 && (
        <Paper variant="outlined" sx={{ overflow: 'hidden' }}>
          <List disablePadding>
            {clubs.data.map((club, index) => (
              <ClubRow key={club.id} club={club} divider={index < clubs.data.length - 1} />
            ))}
          </List>
        </Paper>
      )}
    </Stack>
  );
}

function ClubRow({ club, divider }: { club: Club; divider: boolean }) {
  const facts = [
    club.hidden && 'Hidden',
    club.manages && 'You manage it',
    club.upcoming > 0 && `${club.upcoming} coming up`,
  ].filter(Boolean).join(' · ');
  return (
    <ListItem
      disablePadding
      divider={divider}
      secondaryAction={<SubscribeButton club={club} size="small" />}
      sx={{ '& .MuiListItemSecondaryAction-root': { right: 12 } }}
    >
      <ListItemButton component={Link} to={`/events/clubs/${club.id}`} sx={{ pr: '124px !important' }}>
        <ListItemAvatar>
          <Avatar src={club.logo ? serverUrl(club.logo) : undefined} alt="">{club.name[0]}</Avatar>
        </ListItemAvatar>
        <ListItemText
          primary={club.name}
          secondary={facts || undefined}
          slotProps={{ primary: { sx: { fontWeight: 600 } } }}
          sx={{ minWidth: 0, overflowWrap: 'anywhere' }}
        />
      </ListItemButton>
    </ListItem>
  );
}
