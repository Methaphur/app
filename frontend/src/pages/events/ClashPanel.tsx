import Alert from '@mui/material/Alert';
import AlertTitle from '@mui/material/AlertTitle';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import { whereOf, type Clash, type Clashes } from '../../api/events';
import { formatDay } from '../../api/posts';
import { formatClock, formatWhen } from '../../utils/dates';

const describe = (clash: Clash, when: string) =>
  [`${clash.title} (${clash.club_name})`, when, whereOf(clash)].filter(Boolean).join(', ');

/** What else is on when an event is planned. Only ever a warning. */
export default function ClashPanel({ clashes }: { clashes: Clashes | undefined }) {
  if (!clashes) return null;
  const sameVenue = clashes.clashes.filter((clash) => clash.same_venue);
  const atOnce = clashes.clashes.filter((clash) => !clash.same_venue);
  const shown = new Set(clashes.clashes.map((clash) => clash.id));
  const thatDay = clashes.that_day.filter((clash) => !shown.has(clash.id));

  return (
    <Stack spacing={1} aria-live="polite">
      {sameVenue.length > 0 && (
        <Alert severity="error">
          <AlertTitle>The same place is booked then</AlertTitle>
          {sameVenue.map((clash) => <div key={clash.id}>{describe(clash, formatWhen(clash.start, clash.end))}</div>)}
        </Alert>
      )}
      {atOnce.length > 0 && (
        <Alert severity="warning">
          <AlertTitle>Also on at that time</AlertTitle>
          {atOnce.map((clash) => <div key={clash.id}>{describe(clash, formatWhen(clash.start, clash.end))}</div>)}
        </Alert>
      )}
      {clashes.periods.map((period) => (
        <Alert key={period.id} severity={period.kind === 'exams' ? 'warning' : 'info'}>
          It's during {period.name} ({formatDay(period.first_day)}
          {period.last_day !== period.first_day && ` – ${formatDay(period.last_day)}`}).
        </Alert>
      ))}
      {clashes.clashes.length === 0 && <Alert severity="success">Nothing else is on at that time.</Alert>}
      {thatDay.length > 0 && (
        <Typography variant="body2" color="text.secondary" component="div">
          Also on that day:
          {thatDay.map((clash) => (
            <div key={clash.id}>{describe(clash, `${formatClock(clash.start)} – ${formatClock(clash.end)}`)}</div>
          ))}
        </Typography>
      )}
      <Typography variant="body2" color="text.secondary">
        You can still choose a time that clashes.
      </Typography>
    </Stack>
  );
}
