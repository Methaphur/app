import Checkbox from '@mui/material/Checkbox';
import FormControlLabel from '@mui/material/FormControlLabel';
import FormLabel from '@mui/material/FormLabel';
import MenuItem from '@mui/material/MenuItem';
import Radio from '@mui/material/Radio';
import RadioGroup from '@mui/material/RadioGroup';
import Skeleton from '@mui/material/Skeleton';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import { useState } from 'react';
import { Navigate, useNavigate, useParams } from 'react-router-dom';
import { ApiError } from '../../api/client';
import { addEvent, changeEvent, EVENT_CATEGORIES, REPEATS, type ClubEvent } from '../../api/events';
import { todayForInput, type Details } from '../../api/posts';
import BackLink from '../../components/BackLink';
import ConfirmDialog from '../../components/ConfirmDialog';
import { Field } from '../../components/Fields';
import Form from '../../components/Form';
import LoadError from '../../components/LoadError';
import PhotoField, { type Photo } from '../../components/posts/PhotoField';
import { useForm } from '../../components/useForm';
import { useGoBack } from '../../navigation/navStore';
import { fromInputs, toInputs } from '../../utils/dates';
import { hasClashes } from './calendar';
import ClashPanel from './ClashPanel';
import { useClashes, useEvent, useManagedClubs, useRefreshEvents, useVenues } from './useEvents';

// The choice of a place that isn't one of the venues.
const ELSEWHERE = 'elsewhere';

/** Loads the event in the page's address, then shows the form for it. */
export function EditEventPage() {
  const id = Number(useParams().id);
  const { event, error, refetch } = useEvent(id);
  if (error) return <LoadError message={error} onRetry={refetch} />;
  if (!event) return <Skeleton variant="rounded" height={320} />;
  if (!event.manages) return <Navigate to={`/events/${id}`} replace />;
  return <EventFormPage event={event} />;
}

function initial(event?: ClubEvent) {
  const start = event ? toInputs(event.start) : { day: '', time: '' };
  const end = event ? toInputs(event.end) : { day: '', time: '' };
  return {
    club: event ? String(event.club) : '',
    title: event?.title ?? '',
    category: event?.category ?? '',
    day: start.day,
    start: start.time,
    endDay: end.day,
    end: end.time,
    venue: event ? (event.venue === null ? ELSEWHERE : String(event.venue)) : '',
    place: event?.place ?? '',
    description: event?.description ?? '',
    link: event?.link ?? '',
    repeat: '',
    until: '',
  };
}

export default function EventFormPage({ event }: { event?: ClubEvent }) {
  const navigate = useNavigate();
  const goBack = useGoBack();
  const refresh = useRefreshEvents();
  const clubs = useManagedClubs();
  const venues = useVenues();
  const [values, setValues] = useState(() => initial(event));
  const [poster, setPoster] = useState<Photo>(event?.poster ?? null);
  // Whether it ends on a later day than it starts.
  const [long, setLong] = useState(Boolean(event && values.endDay !== values.day));
  // For an event in a series: whether to change the rest of the series too.
  const [rest, setRest] = useState(false);
  const [asking, setAsking] = useState(false);

  // The only club they manage is the one it's for.
  const club = values.club || (clubs.data?.length === 1 ? String(clubs.data[0].id) : '');
  const start = fromInputs(values.day, values.start);
  const end = fromInputs(long ? values.endDay : values.day, values.end);
  const venue = values.venue === ELSEWHERE ? '' : values.venue;
  const planned = start && end && end > start;
  const changedWhen = !event || start !== event.start || end !== event.end || venue !== String(event.venue ?? '');
  const clashes = useClashes(planned ? {
    start, end, venue,
    repeat: event ? '' : values.repeat,
    until: event ? '' : values.until,
    exclude: event ? String(event.id) : '',
    scope: rest ? 'upcoming' : '',
  } : null);

  const form = useForm(
    async () => {
      if (!start || !end) throw new ApiError(400, 'Say when it is.', { start: 'Choose a day and a time.' });
      const details: Details = {
        club: Number(club),
        title: values.title,
        category: values.category,
        start,
        end,
        venue: venue ? Number(venue) : null,
        place: values.place,
        description: values.description,
        link: values.link,
        // A path is the poster that's there already, so there's nothing to send.
        ...(typeof poster !== 'string' && { poster }),
        ...(!event && values.repeat && { repeat: values.repeat, until: values.until }),
      };
      const saved = await (event ? changeEvent(event.id, details, rest) : addEvent(details));
      // Wait, so that the old version isn't what people see next.
      await refresh();
      // An edit goes back to the event, so that it isn't in the history twice.
      if (event) goBack(`/events/${saved.id}`);
      else navigate(`/events/${saved.id}`, { replace: true });
    },
    () => setAsking(false),
  );

  // Clashes are only a warning, but one to see before posting.
  const submit = () => {
    if (changedWhen && hasClashes(clashes.data)) setAsking(true);
    else form.submit();
  };

  const field = (name: keyof ReturnType<typeof initial>) => ({
    value: values[name],
    onChange: (value: string) => setValues({ ...values, [name]: value }),
    error: form.fields[name],
  });
  const today = todayForInput();
  // One that has started can stay, so that the rest can still be edited.
  const earliest = event && values.day < today ? values.day : today;

  if (clubs.error) return <LoadError message={clubs.error.message} onRetry={() => clubs.refetch()} />;
  if (!clubs.data) return <Skeleton variant="rounded" height={320} />;
  if (clubs.data.length === 0 && !event) {
    return (
      <Stack spacing={2.5}>
        <BackLink to="/events">Events</BackLink>
        <Typography>Only the managers of a club can post its events. Ask a moderator to add you to your club.</Typography>
      </Stack>
    );
  }

  return (
    <Stack spacing={2.5}>
      <BackLink to={event ? `/events/${event.id}` : '/events'}>{event ? 'The event' : 'Events'}</BackLink>
      <Typography variant="h1">{event ? 'Change the event' : 'New event'}</Typography>
      <Form onSubmit={submit} busy={form.busy} error={form.error} submitLabel={event ? 'Save' : 'Post'}>
        {event?.series && (
          <Stack>
            <FormLabel id="scope">This event is one of a series</FormLabel>
            <RadioGroup aria-labelledby="scope" value={rest ? 'rest' : 'one'} onChange={(_, value) => setRest(value === 'rest')}>
              <FormControlLabel value="one" control={<Radio />} label="Change only this one" />
              <FormControlLabel value="rest" control={<Radio />} label="Change this one and the rest of the series" />
            </RadioGroup>
          </Stack>
        )}
        <Field label="Club" select disabled={Boolean(event)} {...field('club')} value={club}>
          {event && <MenuItem value={String(event.club)}>{event.club_name}</MenuItem>}
          {clubs.data.filter((each) => each.id !== event?.club).map((each) => (
            <MenuItem key={each.id} value={String(each.id)}>{each.name}</MenuItem>
          ))}
        </Field>
        <Field label="Title" placeholder="Intro to Rust" slotProps={{ htmlInput: { maxLength: 200 } }} {...field('title')} />
        <Field label="Kind of event" select {...field('category')}>
          {EVENT_CATEGORIES.map((name) => <MenuItem key={name} value={name}>{name}</MenuItem>)}
        </Field>

        <Field
          label="Day"
          type="date"
          slotProps={{ htmlInput: { min: earliest }, inputLabel: { shrink: true } }}
          {...field('day')}
          error={form.fields.start}
        />
        <Stack direction="row" spacing={2}>
          <Field label="Starts" type="time" slotProps={{ inputLabel: { shrink: true } }} {...field('start')} error={undefined} />
          <Field label="Ends" type="time" slotProps={{ inputLabel: { shrink: true } }} {...field('end')} />
        </Stack>
        <FormControlLabel
          control={<Checkbox checked={long} onChange={(_, checked) => {
            setLong(checked);
            if (checked && !values.endDay) setValues({ ...values, endDay: values.day });
          }} />}
          label="It ends on another day"
          sx={{ mt: '8px !important' }}
        />
        {long && (
          <Field
            label="Last day"
            type="date"
            slotProps={{ htmlInput: { min: values.day || earliest }, inputLabel: { shrink: true } }}
            {...field('endDay')}
          />
        )}

        {!event && (
          <Stack direction="row" spacing={2}>
            <Field label="Repeats" select required={false} {...field('repeat')} slotProps={{ select: { displayEmpty: true }, inputLabel: { shrink: true } }}>
              <MenuItem value="">Doesn't repeat</MenuItem>
              {Object.entries(REPEATS).map(([value, label]) => <MenuItem key={value} value={value}>{label}</MenuItem>)}
            </Field>
            {values.repeat && (
              <Field
                label="Until"
                type="date"
                slotProps={{ htmlInput: { min: values.day || earliest }, inputLabel: { shrink: true } }}
                {...field('until')}
              />
            )}
          </Stack>
        )}

        <Field label="Where" select {...field('venue')}>
          {(venues.data ?? []).map((each) => <MenuItem key={each.id} value={String(each.id)}>{each.name}</MenuItem>)}
          {event?.venue && !venues.data?.some((each) => each.id === event.venue) && (
            <MenuItem value={String(event.venue)}>{event.venue_name}</MenuItem>
          )}
          <MenuItem value={ELSEWHERE}>Somewhere else</MenuItem>
        </Field>
        {values.venue && (
          <Field
            label={values.venue === ELSEWHERE ? 'Where is it?' : 'Room, or more about where (optional)'}
            required={values.venue === ELSEWHERE}
            placeholder={values.venue === ELSEWHERE ? 'Football ground' : ''}
            slotProps={{ htmlInput: { maxLength: 200 } }}
            {...field('place')}
          />
        )}

        {planned && <ClashPanel clashes={clashes.data} />}

        <Field
          label="Describe it (optional)"
          required={false}
          multiline
          minRows={4}
          slotProps={{ htmlInput: { maxLength: 5000 } }}
          {...field('description')}
        />
        <Field
          label="Link to register or find out more (optional)"
          required={false}
          slotProps={{ htmlInput: { maxLength: 500, inputMode: 'url', autoCapitalize: 'none' } }}
          {...field('link')}
        />
        <PhotoField value={poster} onChange={setPoster} error={form.fields.poster} optional />
      </Form>

      <ConfirmDialog
        open={asking}
        title={event ? 'Save it anyway?' : 'Post it anyway?'}
        confirmLabel={event ? 'Save anyway' : 'Post anyway'}
        busy={form.busy}
        error={form.error}
        onConfirm={form.submit}
        onClose={() => setAsking(false)}
      >
        <Typography>Something else is on at that time, or it's during exams. People may have to choose.</Typography>
      </ConfirmDialog>
    </Stack>
  );
}
