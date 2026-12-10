import Alert from '@mui/material/Alert';
import Checkbox from '@mui/material/Checkbox';
import FormControlLabel from '@mui/material/FormControlLabel';
import ListItemText from '@mui/material/ListItemText';
import MenuItem from '@mui/material/MenuItem';
import Skeleton from '@mui/material/Skeleton';
import Stack from '@mui/material/Stack';
import Switch from '@mui/material/Switch';
import TextField, { type TextFieldProps } from '@mui/material/TextField';
import ToggleButton from '@mui/material/ToggleButton';
import ToggleButtonGroup from '@mui/material/ToggleButtonGroup';
import Typography from '@mui/material/Typography';
import { useEffect, useState, type ReactNode } from 'react';
import type { Kind, Level, PreferenceChanges, Preferences } from '../../api/notifications';
import { OPPORTUNITY_CATEGORIES } from '../../api/posts';
import BackLink from '../../components/BackLink';
import LoadError from '../../components/LoadError';
import { HAS_ALERTS } from '../../native/alerts';
import { useListingChoices } from '../listings/useListingChoices';
import PhoneSettings from './PhoneSettings';
import Section from './Section';
import { usePreferences } from './usePreferences';

interface SectionProps {
  preferences: Preferences;
  change: (changes: PreferenceChanges) => void;
}

export default function SettingsPage() {
  const { preferences, change, error, saveError, refetch } = usePreferences();
  return (
    <Stack spacing={2.5}>
      <BackLink to="/notifications">Notifications</BackLink>
      <div>
        <Typography variant="h1">Choose what you get</Typography>
        <Typography color="text.secondary">
          "App" puts it on the notifications page. "Phone" also alerts you, if you have the Android app and turn alerts on there.
        </Typography>
      </div>
      {HAS_ALERTS && <PhoneSettings />}
      {saveError && <Alert severity="error">That wasn't saved. {saveError}</Alert>}
      {!preferences && (error ? <LoadError message={error} onRetry={refetch} /> : <Skeleton variant="rounded" height={320} />)}
      {preferences && (
        <>
          <NewPosts preferences={preferences} change={change} />
          <Section
            title="Events"
            hint="About the clubs you subscribe to, on their pages, and the events you say you're interested in. You're reminded two hours before, or the evening before a morning event."
          >
            <LevelField label="A club you subscribe to posts an event" kind="club_event" preferences={preferences} change={change} />
            <LevelField label="One moves or is cancelled" kind="event_changed" preferences={preferences} change={change} />
            <LevelField label="One you're interested in is about to start" kind="event_soon" preferences={preferences} change={change} />
          </Section>
          <Section title="Things you've saved in Careers" hint="You're reminded a week before the deadline, and the day before.">
            <LevelField label="The deadline is near or changes, or it closes" kind="deadline" preferences={preferences} change={change} />
          </Section>
          <Section title="Things you're selling">
            <LevelField label="Someone makes an offer" kind="offer" preferences={preferences} change={change} />
            <LevelField label="Someone bids in your auction" kind="bid" preferences={preferences} change={change} />
            <LevelField label="Your auction ends" kind="auction_over" preferences={preferences} change={change} />
          </Section>
          <Section
            title="Things you want to buy"
            hint="Whatever you've bid on, made an offer for, or followed. Use the bell on a listing to follow it, or to stop hearing about it."
          >
            <LevelField label="Someone else bids" kind="rival_bid" preferences={preferences} change={change}>
              <Choices
                label="Which bids"
                value={preferences.rival_bids}
                options={{ every: 'Every bid', outbid: 'Only when mine is beaten' }}
                onChange={(rival_bids) => change({ rival_bids })}
              />
            </LevelField>
            <LevelField label="An auction ends within an hour" kind="ending_soon" preferences={preferences} change={change} />
            <LevelField label="An auction closes or re-opens" kind="auction_news" preferences={preferences} change={change} />
            <LevelField label="Your offer is accepted, or it's sold" kind="offer_news" preferences={preferences} change={change} />
          </Section>
          <QuietHours preferences={preferences} change={change} />
        </>
      )}
    </Stack>
  );
}

function NewPosts({ preferences, change }: SectionProps) {
  const { data: choices } = useListingChoices();
  return (
    <Section title="New posts">
      <LevelField label="Something for sale" kind="new_listing" preferences={preferences} change={change}>
        <Categories
          value={choices ? preferences.listing_categories : []}
          options={choices?.categories ?? []}
          onChange={(listing_categories) => change({ listing_categories })}
        />
        <Choices
          label="How it's sold"
          value={preferences.listing_selling}
          options={{ any: 'Either way', sale: 'For a set price', auction: 'By auction' }}
          onChange={(listing_selling) => change({ listing_selling })}
        />
        <SavedField
          label="Highest price, in rupees"
          placeholder="Any price"
          value={preferences.listing_max_price === null ? '' : String(preferences.listing_max_price)}
          clean={(value) => value.replace(/\D/g, '').slice(0, 7)}
          onSave={(value) => change({ listing_max_price: value === '' ? null : Number(value) })}
          slotProps={{ htmlInput: { inputMode: 'numeric' }, inputLabel: { shrink: true } }}
        />
        <Words value={preferences.listing_words} onSave={(listing_words) => change({ listing_words })} example="bicycle, guitar" />
      </LevelField>
      <LevelField label="Something lost or found" kind="new_lnf" preferences={preferences} change={change}>
        <Choices
          label="Which"
          value={preferences.lnf_kind}
          options={{ any: 'Lost and found', Lost: 'Only lost', Found: 'Only found' }}
          onChange={(lnf_kind) => change({ lnf_kind })}
        />
        <Words value={preferences.lnf_words} onSave={(lnf_words) => change({ lnf_words })} example="keys, wallet" />
      </LevelField>
      <LevelField label="Something in Careers" kind="new_opportunity" preferences={preferences} change={change}>
        <Categories
          value={preferences.opportunity_categories}
          options={OPPORTUNITY_CATEGORIES}
          onChange={(opportunity_categories) => change({ opportunity_categories })}
        />
        <Words value={preferences.opportunity_words} onSave={(opportunity_words) => change({ opportunity_words })} example="physics, TIFR" />
      </LevelField>
      <LevelField label="An event, from any club" kind="new_event" preferences={preferences} change={change} />
    </Section>
  );
}

function QuietHours({ preferences: { quiet_from, quiet_to }, change }: SectionProps) {
  const on = quiet_from !== null && quiet_to !== null;
  return (
    <Section title="Quiet hours" hint="Your phone stays silent, then shows what you missed.">
      <FormControlLabel
        control={<Switch checked={on} onChange={() => change(on ? { quiet_from: null, quiet_to: null } : { quiet_from: '23:00', quiet_to: '07:00' })} />}
        label="Have quiet hours"
      />
      {on && (
        <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
          <SavedField label="From" type="time" value={quiet_from.slice(0, 5)} onSave={(quiet_from) => quiet_from && change({ quiet_from })} />
          <SavedField label="Until" type="time" value={quiet_to.slice(0, 5)} onSave={(quiet_to) => quiet_to && change({ quiet_to })} />
        </Stack>
      )}
    </Section>
  );
}

// --- Parts ---

const LEVELS: Record<Level, string> = { off: 'Off', app: 'App', phone: 'Phone' };

/** Whether and how to be told about something, and then any details. */
function LevelField({ label, kind, preferences, change, children }: SectionProps & { label: string; kind: Kind; children?: ReactNode }) {
  const level = preferences.levels[kind];
  return (
    <Stack spacing={2}>
      <Stack direction="row" useFlexGap sx={{ gap: 1, flexWrap: 'wrap', alignItems: 'center', justifyContent: 'space-between' }}>
        <Typography>{label}</Typography>
        <ToggleButtonGroup
          exclusive
          size="small"
          color="primary"
          aria-label={label}
          value={level}
          onChange={(_, value: Level | null) => value && change({ levels: { [kind]: value } })}
        >
          {Object.entries(LEVELS).map(([value, name]) => (
            <ToggleButton key={value} value={value} sx={{ px: 1.5, textTransform: 'none' }}>{name}</ToggleButton>
          ))}
        </ToggleButtonGroup>
      </Stack>
      {children && level !== 'off' && (
        <Stack spacing={2} sx={{ pl: 2, borderLeft: 2, borderColor: 'divider' }}>{children}</Stack>
      )}
    </Stack>
  );
}

interface CategoriesProps {
  value: string[];
  options: string[];
  onChange: (value: string[]) => void;
}

/** Any number of them. */
function Categories({ value, options, onChange }: CategoriesProps) {
  return (
    <TextField
      select
      fullWidth
      size="small"
      label="Categories"
      value={value}
      onChange={(event) => onChange(event.target.value as unknown as string[])}
      slotProps={{
        inputLabel: { shrink: true },
        select: {
          multiple: true,
          displayEmpty: true,
          renderValue: (names) => (names as string[]).join(', ') || 'All of them',
        },
      }}
    >
      {options.map((name) => (
        <MenuItem key={name} value={name} dense>
          <Checkbox checked={value.includes(name)} />
          <ListItemText primary={name} />
        </MenuItem>
      ))}
    </TextField>
  );
}

interface ChoicesProps<T extends string> {
  label: string;
  value: T;
  options: Record<T, string>;
  onChange: (value: T) => void;
}

function Choices<T extends string>({ label, value, options, onChange }: ChoicesProps<T>) {
  return (
    <TextField select fullWidth size="small" label={label} value={value} onChange={(event) => onChange(event.target.value as T)}>
      {Object.entries<string>(options).map(([option, name]) => <MenuItem key={option} value={option}>{name}</MenuItem>)}
    </TextField>
  );
}

type SavedFieldProps = Omit<TextFieldProps, 'value' | 'onChange'> & {
  value: string;
  onSave: (value: string) => void;
  clean?: (value: string) => string;
};

/** Saves when people move on to something else, rather than as they type. */
function SavedField({ value, onSave, clean = (text) => text, ...rest }: SavedFieldProps) {
  const [text, setText] = useState(value);
  useEffect(() => setText(value), [value]);
  const save = () => {
    if (text !== value) onSave(text);
  };
  return (
    <TextField
      fullWidth
      size="small"
      value={text}
      onChange={(event) => setText(clean(event.target.value))}
      onBlur={save}
      onKeyDown={(event) => event.key === 'Enter' && save()}
      {...rest}
    />
  );
}

function Words({ value, onSave, example }: { value: string; onSave: (value: string) => void; example: string }) {
  return (
    <SavedField
      label="Only if it mentions"
      placeholder={`Anything, or words like: ${example}`}
      helperText="Separate with commas. Any one of them will do."
      value={value}
      onSave={onSave}
      slotProps={{ htmlInput: { maxLength: 500 }, inputLabel: { shrink: true } }}
    />
  );
}
