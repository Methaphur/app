import { api } from './client';
import type { Auction, Person } from './trading';

export interface Contact {
  name: string;
  email: string;
  /** Empty unless they chose to add it, like the next. */
  phone: string;
  other: string;
}

/** What Lost & Found items, listings and opportunities have in common. */
export interface Post {
  id: number;
  /** Its path on the server. */
  photo: string | null;
  created: string;
  /** Hidden by a moderator. Only its owner ever sees it. */
  hidden: boolean;
  mine: boolean;
  /** Who posted it. Missing from lists. */
  contact: Contact | null;
  description: string;
}

export interface LostItem extends Post {
  kind: 'Lost' | 'Found';
  /** What it is, in the poster's own words. */
  category: string;
  location: string;
  /** Such as 2026-12-31. */
  date: string;
  claimed: boolean;
}

export interface Listing extends Post {
  title: string;
  category: string;
  /** In rupees. */
  price: number;
  condition: string;
  location: string;
  sold: boolean;
  /** How it was sold through the app. Only the seller and the buyer are told. */
  sale: { price: number; buyer: Person; yours: boolean } | null;
  /** If it is one. Then the price is where it starts. */
  auction: Auction | null;
}

export interface Opportunity extends Post {
  /** One of OPPORTUNITY_CATEGORIES. */
  category: string;
  title: string;
  organisation: string;
  /** Empty if there isn't one. */
  link: string;
  /** The last day to apply, such as 2026-12-31. For a talk, the day of it. */
  deadline: string | null;
  closed: boolean;
  /** Whether you want to be reminded of it. */
  saved: boolean;
}

/** Each section's path, both in the app and in the API, and what's in it. */
export interface Sections {
  lnf: LostItem;
  listings: Listing;
  careers: Opportunity;
}

export type Section = keyof Sections;

export interface PostPage<T> {
  results: T[];
  next: string | null;
}

export interface ListingChoices {
  categories: string[];
  conditions: string[];
  locations: string[];
}

export type Filters = Record<string, string>;

export function getPosts<S extends Section>(section: S, filters: Filters, page: number) {
  const params = new URLSearchParams(Object.entries(filters).filter(([, value]) => value));
  params.set('page', String(page));
  return api<PostPage<Sections[S]>>('GET', `${section}/?${params}`);
}

export const getPost = <S extends Section>(section: S, id: number) =>
  api<Sections[S]>('GET', `${section}/${id}/`);

export type Details = Record<string, string | number | boolean | File | null>;

/** A photo can only be sent in a form, and null can only be sent in JSON. */
export function encodeDetails(details: Details): Details | FormData {
  if (!Object.values(details).some((value) => value instanceof File)) return details;
  const form = new FormData();
  for (const [name, value] of Object.entries(details)) {
    if (value !== null) form.append(name, value instanceof File ? value : String(value));
  }
  return form;
}

export const addPost = (section: Section, details: Details) =>
  api<Post>('POST', `${section}/`, encodeDetails(details));

/** Changes only the details given. */
export const changePost = (section: Section, id: number, details: Details) =>
  api<Post>('PATCH', `${section}/${id}/`, encodeDetails(details));

export const deletePost = (section: Section, id: number) => api('DELETE', `${section}/${id}/`);

export const getListingChoices = () => api<ListingChoices>('GET', 'listings/choices/');

/** The server has the same list. */
export const OPPORTUNITY_CATEGORIES = [
  'Internship', 'PhD', 'Conference', 'Workshop or school', 'Job or postdoc', 'Scholarship or exam', 'Talk or event',
];

/** What the date of an opportunity is. */
export const dateLabel = (category: string) => (category === 'Talk or event' ? 'Date' : 'Deadline');

export const saveOpportunity = (id: number, on: boolean) => api('PUT', `careers/${id}/saved/`, { on });

export const formatRupees = (rupees: number) => `₹${rupees.toLocaleString('en-IN')}`;

export const formatPrice = (rupees: number) => (rupees === 0 ? 'Free' : formatRupees(rupees));

export const formatDay = (date: string) => new Date(date).toLocaleDateString('en-IN', { dateStyle: 'medium' });

/** Such as "8 Dec, 9:21 am". */
export const formatTime = (time: string) =>
  new Date(time).toLocaleString('en-IN', { day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit' });

/** Today here, as a date input wants it. Not toISOString, which gives the day in London. */
export function todayForInput(now = new Date()) {
  const pad = (n: number) => String(n).padStart(2, '0');
  return `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`;
}

/** How many days until a date such as 2026-12-31. Negative once it has passed. */
export function daysUntil(date: string, now = new Date()) {
  // As if both were in London, where every day is as long as the next.
  return Math.round((Date.parse(date) - Date.parse(todayForInput(now))) / 86_400_000);
}

/** Such as "31 Dec 2026 (in 5 days)", if it's soon. */
export function formatDeadline(date: string, now = new Date()) {
  const days = daysUntil(date, now);
  if (days < 0) return `${formatDay(date)} (over)`;
  if (days > 14) return formatDay(date);
  return `${formatDay(date)} (${days === 0 ? 'today' : days === 1 ? 'tomorrow' : `in ${days} days`})`;
}
