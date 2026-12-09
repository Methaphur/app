import { api, serverUrl } from './client';
import { encodeDetails, type Details, type Filters, type PostPage } from './posts';

/** The server has the same list. */
export const EVENT_CATEGORIES = ['Talk', 'Workshop', 'Competition', 'Cultural', 'Sports', 'Meeting', 'Other'];

export type Repeat = 'weekly' | 'fortnightly';

export const REPEATS: Record<Repeat, string> = { weekly: 'Weekly', fortnightly: 'Fortnightly' };

export interface ClubEvent {
  id: number;
  club: number;
  club_name: string;
  title: string;
  category: string;
  description: string;
  start: string;
  end: string;
  venue: number | null;
  venue_name: string | null;
  /** Somewhere other than a venue, or more about where. */
  place: string;
  link: string;
  /** Its path on the server. */
  poster: string | null;
  cancelled: boolean;
  /** Hidden by a moderator. Only the club's managers see it. */
  hidden: boolean;
  series: { repeat: Repeat; until: string } | null;
  /** Whether you manage its club. */
  manages: boolean;
  interested: boolean;
  interest_count: number;
  created: string;
}

export interface Club {
  id: number;
  name: string;
  about: string;
  logo: string | null;
  hidden: boolean;
  manages: boolean;
  subscribed: boolean;
  subscribers: number;
  /** How many events it has coming up. */
  upcoming: number;
}

export interface Venue {
  id: number;
  name: string;
}

export interface Period {
  id: number;
  name: string;
  kind: 'exams' | 'holiday' | 'other';
  first_day: string;
  last_day: string;
}

/** Another event at the same time as one being planned. */
export interface Clash {
  id: number;
  title: string;
  club_name: string;
  start: string;
  end: string;
  venue_name: string | null;
  place: string;
  same_venue: boolean;
}

export interface Clashes {
  clashes: Clash[];
  periods: Period[];
  /** Everything else on the day it starts. */
  that_day: Clash[];
}

const query = (filters: Filters) => new URLSearchParams(Object.entries(filters).filter(([, value]) => value));

/** Upcoming events, a page at a time. */
export function getEvents(filters: Filters, page: number) {
  const params = query(filters);
  params.set('page', String(page));
  return api<PostPage<ClubEvent>>('GET', `events/?${params}`);
}

/** Every event on between two days, such as 2026-12-01. */
export function getEventsBetween(from: string, to: string, filters: Filters) {
  const params = query({ ...filters, from, to });
  return api<ClubEvent[]>('GET', `events/?${params}`);
}

export const getEvent = (id: number) => api<ClubEvent>('GET', `events/${id}/`);

export const addEvent = (details: Details) => api<ClubEvent>('POST', 'events/', encodeDetails(details));

/** Changes only the details given. With `rest`, the rest of its series too. */
export const changeEvent = (id: number, details: Details, rest = false) =>
  api<ClubEvent>('PATCH', `events/${id}/${rest ? '?scope=upcoming' : ''}`, encodeDetails(details));

export const setInterested = (id: number, on: boolean) => api('PUT', `events/${id}/interested/`, { on });

export const getClashes = (params: Filters) => api<Clashes>('GET', `events/clashes/?${query(params)}`);

export const getClubs = (filters: Filters = {}) => api<Club[]>('GET', `events/clubs/?${query(filters)}`);

export const getClub = (id: number) => api<Club>('GET', `events/clubs/${id}/`);

export const changeClub = (id: number, details: Details) => api<Club>('PATCH', `events/clubs/${id}/`, encodeDetails(details));

export const setSubscribed = (id: number, on: boolean) => api('PUT', `events/clubs/${id}/subscribed/`, { on });

export const getVenues = () => api<Venue[]>('GET', 'events/venues/');

export const getPeriods = (from: string, to: string) => api<Period[]>('GET', `events/periods/?${query({ from, to })}`);

/** Where an event is, such as "LH1, room 2". */
export const whereOf = (event: Pick<ClubEvent, 'venue_name' | 'place'>) =>
  [event.venue_name, event.place].filter(Boolean).join(', ');

/** A full address, which calendar apps need. The website's server is wherever it was opened from. */
const absolute = (path: string) => new URL(serverUrl(path), window.location.href).href;

export const eventCalendarUrl = (id: number) => absolute(`/api/events/${id}/calendar.ics`);

export const clubCalendarUrl = (id: number) => absolute(`/api/events/clubs/${id}/calendar.ics`);

/** The same, for calendar apps to subscribe to rather than import once. */
export const clubWebcalUrl = (id: number) => clubCalendarUrl(id).replace(/^https?:/, 'webcal:');

/** Such as 20261212T123000Z, as Google Calendar wants. */
const googleTime = (moment: string) => new Date(moment).toISOString().replace(/[-:]/g, '').replace(/\.\d{3}/, '');

/** A page of Google Calendar with the event filled in, ready to add. */
export function googleCalendarUrl(event: ClubEvent) {
  const params = new URLSearchParams({
    action: 'TEMPLATE',
    text: event.title,
    dates: `${googleTime(event.start)}/${googleTime(event.end)}`,
    details: [event.description, event.link, event.club_name].filter(Boolean).join('\n\n'),
    location: whereOf(event),
  });
  return `https://calendar.google.com/calendar/render?${params}`;
}
