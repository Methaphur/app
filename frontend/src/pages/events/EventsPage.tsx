import PreviousIcon from '@mui/icons-material/ChevronLeft';
import NextIcon from '@mui/icons-material/ChevronRight';
import SearchIcon from '@mui/icons-material/Search';
import Alert from '@mui/material/Alert';
import Button from '@mui/material/Button';
import IconButton from '@mui/material/IconButton';
import InputAdornment from '@mui/material/InputAdornment';
import List from '@mui/material/List';
import ListSubheader from '@mui/material/ListSubheader';
import MenuItem from '@mui/material/MenuItem';
import Paper from '@mui/material/Paper';
import Skeleton from '@mui/material/Skeleton';
import Stack from '@mui/material/Stack';
import TextField from '@mui/material/TextField';
import ToggleButton from '@mui/material/ToggleButton';
import ToggleButtonGroup from '@mui/material/ToggleButtonGroup';
import Typography from '@mui/material/Typography';
import { Fragment } from 'react';
import { Link } from 'react-router-dom';
import { EVENT_CATEGORIES, type ClubEvent, type Period } from '../../api/events';
import { formatDay, todayForInput, type Filters } from '../../api/posts';
import LoadError from '../../components/LoadError';
import { FilterChip } from '../../components/posts/PostFilters';
import PostResults from '../../components/posts/PostResults';
import { useFilters } from '../../components/posts/usePosts';
import { useAuthStore } from '../../datastore/authStore';
import { useBackHandler } from '../../navigation/back';
import { addMonths, dayOf, formatDayName, formatMonth, monthGrid, monthOf } from '../../utils/dates';
import { byDay, periodColour } from './calendar';
import EventRow from './EventRow';
import MonthCalendar from './MonthCalendar';
import { useEventList, useEventsBetween, useManagedClubs, usePeriods } from './useEvents';

// What the server filters by.
const LIST_FILTERS = ['q', 'category', 'subscribed', 'interested'];

export default function EventsPage() {
  const [filters, change] = useFilters([...LIST_FILTERS, 'view', 'month', 'day']);
  const loggedIn = useAuthStore((state) => state.session !== null);
  const managed = useManagedClubs();
  const asList = filters.view === 'list';
  const listFilters = Object.fromEntries(LIST_FILTERS.map((name) => [name, filters[name]]));

  return (
    <Stack spacing={2.5}>
      <Stack direction="row" sx={{ justifyContent: 'space-between', alignItems: 'start', gap: 2 }}>
        <div>
          <Typography variant="h1">Events</Typography>
          <Typography color="text.secondary">What the clubs are up to</Typography>
        </div>
        <Stack direction="row" useFlexGap sx={{ gap: 1, flexWrap: 'wrap', justifyContent: 'end' }}>
          <Button variant="outlined" component={Link} to="/events/clubs">Clubs</Button>
          {(managed.data?.length ?? 0) > 0 && <Button variant="contained" component={Link} to="/events/new">New event</Button>}
        </Stack>
      </Stack>

      <Stack spacing={1.5}>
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
        <Stack direction="row" useFlexGap sx={{ gap: 1, flexWrap: 'wrap', alignItems: 'center' }}>
          <ToggleButtonGroup
            size="small"
            exclusive
            value={asList ? 'list' : 'month'}
            onChange={(_, view) => view && change({ view: view === 'list' ? 'list' : '' })}
            aria-label="Show as"
          >
            <ToggleButton value="month">Month</ToggleButton>
            <ToggleButton value="list">List</ToggleButton>
          </ToggleButtonGroup>
          {loggedIn && (
            <>
              <FilterChip label="Subscribed" selected={Boolean(filters.subscribed)} onClick={() => change({ subscribed: filters.subscribed ? '' : '1' })} />
              <FilterChip label="Interested" selected={Boolean(filters.interested)} onClick={() => change({ interested: filters.interested ? '' : '1' })} />
            </>
          )}
          <TextField
            select
            size="small"
            value={EVENT_CATEGORIES.includes(filters.category) ? filters.category : ''}
            onChange={(event) => change({ category: event.target.value })}
            slotProps={{ select: { displayEmpty: true, inputProps: { 'aria-label': 'Category' } } }}
            sx={{ ml: 'auto', minWidth: 150 }}
          >
            <MenuItem value="">All kinds</MenuItem>
            {EVENT_CATEGORIES.map((name) => <MenuItem key={name} value={name}>{name}</MenuItem>)}
          </TextField>
        </Stack>
      </Stack>

      {asList
        ? <Upcoming filters={listFilters} />
        : <Month filters={listFilters} month={filters.month} day={filters.day} change={change} />}
    </Stack>
  );
}

function Upcoming({ filters }: { filters: Filters }) {
  const query = useEventList(filters);
  return (
    <PostResults query={query} filtered={Object.values(filters).some(Boolean)}>
      {(events) => <ByDay events={events} />}
    </PostResults>
  );
}

/** Events under the day they start. */
function ByDay({ events }: { events: ClubEvent[] }) {
  const days = [...new Set(events.map((event) => dayOf(event.start)))];
  return (
    <Paper variant="outlined" sx={{ overflow: 'hidden' }}>
      <List disablePadding>
        {days.map((day) => {
          const those = events.filter((event) => dayOf(event.start) === day);
          return (
            <Fragment key={day}>
              <ListSubheader sx={{ lineHeight: '36px', bgcolor: 'action.hover' }}>{formatDayName(day)}</ListSubheader>
              {those.map((event, index) => (
                <EventRow key={event.id} event={event} timeOnly divider={index < those.length - 1} />
              ))}
            </Fragment>
          );
        })}
      </List>
    </Paper>
  );
}

interface MonthProps {
  filters: Filters;
  month: string;
  day: string;
  change: (changes: Filters) => void;
}

function Month({ filters, month: shown, day: picked, change }: MonthProps) {
  const today = todayForInput();
  const month = /^\d{4}-\d{2}$/.test(shown) ? shown : monthOf(today);
  const weeks = monthGrid(month);
  const [from, to] = [weeks[0][0], weeks[weeks.length - 1][6]];
  const events = useEventsBetween(from, to, filters);
  const periods = usePeriods(from, to);
  // Today, unless another day was picked.
  const day = /^\d{4}-\d{2}-\d{2}$/.test(picked) ? picked : monthOf(today) === month ? today : null;
  useBackHandler(Boolean(picked), () => change({ day: '' }));

  const go = (months: number) => change({ month: addMonths(month, months), day: '' });
  const onDay = day && events.data ? byDay(events.data).get(day) ?? [] : [];
  const monthPeriods = (periods.data ?? []).filter((period) => period.first_day <= to && period.last_day >= from);

  return (
    <Stack spacing={2}>
      <Stack direction="row" sx={{ alignItems: 'center', gap: 1 }}>
        <IconButton aria-label="Previous month" onClick={() => go(-1)}><PreviousIcon /></IconButton>
        <Typography variant="h2" component="p" sx={{ flex: 1, textAlign: 'center' }} aria-live="polite">{formatMonth(month)}</Typography>
        <IconButton aria-label="Next month" onClick={() => go(1)}><NextIcon /></IconButton>
      </Stack>
      {monthOf(today) !== month && (
        <Button size="small" onClick={() => change({ month: '', day: '' })} sx={{ alignSelf: 'center', mt: '0 !important' }}>
          Back to today
        </Button>
      )}

      {events.error && <LoadError message={events.error.message} onRetry={() => events.refetch()} />}
      {!events.data && !events.error
        ? <Skeleton variant="rounded" height={340} />
        : (
          <MonthCalendar
            month={month}
            events={events.data ?? []}
            periods={periods.data ?? []}
            today={today}
            selected={day}
            onSelect={(chosen) => change({ day: chosen, ...(monthOf(chosen) !== month && { month: monthOf(chosen) }) })}
          />
        )}

      {monthPeriods.length > 0 && <Periods periods={monthPeriods} />}

      {day && events.data && (
        <Stack spacing={1}>
          <Typography variant="h2">{formatDayName(day)}</Typography>
          {onDay.length > 0
            ? (
              <Paper variant="outlined" sx={{ overflow: 'hidden' }}>
                <List disablePadding>
                  {onDay.map((event, index) => (
                    <EventRow key={event.id} event={event} timeOnly divider={index < onDay.length - 1} />
                  ))}
                </List>
              </Paper>
            )
            : <Typography color="text.secondary">Nothing on that day{Object.values(filters).some(Boolean) ? ' that matches' : ''}.</Typography>}
        </Stack>
      )}
    </Stack>
  );
}

/** Exams, holidays and the like, besides the shading on the calendar. */
function Periods({ periods }: { periods: Period[] }) {
  return (
    <Stack spacing={1}>
      {periods.map((period) => (
        <Alert key={period.id} severity={periodColour(period)} icon={false} sx={{ py: 0 }}>
          <strong>{period.name}</strong>: {formatDay(period.first_day)}
          {period.last_day !== period.first_day && ` – ${formatDay(period.last_day)}`}
        </Alert>
      ))}
    </Stack>
  );
}
