import InterestedIcon from '@mui/icons-material/Star';
import ListItemButton from '@mui/material/ListItemButton';
import ListItemText from '@mui/material/ListItemText';
import { Link } from 'react-router-dom';
import { whereOf, type ClubEvent } from '../../api/events';
import { dayOf, formatClock, formatWhen } from '../../utils/dates';

interface Props {
  event: ClubEvent;
  divider: boolean;
  /** Leave out the day, when the list already says it. */
  timeOnly?: boolean;
  /** Leave out the club, on its own page. */
  hideClub?: boolean;
}

export default function EventRow({ event, divider, timeOnly, hideClub }: Props) {
  const { id, title, start, end, club_name, cancelled, hidden, interested } = event;
  const status = hidden ? 'Hidden' : cancelled ? 'Cancelled' : '';
  const when = timeOnly && dayOf(start) === dayOf(end) ? `${formatClock(start)} – ${formatClock(end)}` : formatWhen(start, end);
  return (
    <ListItemButton component={Link} to={`/events/${id}`} divider={divider} sx={{ alignItems: 'start', gap: 1 }}>
      <ListItemText
        primary={title}
        secondary={[status, when, whereOf(event), hideClub ? '' : club_name].filter(Boolean).join(' · ')}
        slotProps={{
          primary: { sx: { fontWeight: 600, textDecoration: cancelled ? 'line-through' : undefined } },
          secondary: { color: cancelled ? 'text.disabled' : 'text.secondary' },
        }}
        sx={{ minWidth: 0, overflowWrap: 'anywhere' }}
      />
      {interested && <InterestedIcon fontSize="small" color="primary" titleAccess="Interested" sx={{ mt: 1 }} />}
    </ListItemButton>
  );
}
