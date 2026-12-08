import { api } from './client';
import type { Auction, Person } from './trading';

export interface Contact {
  name: string;
  email: string;
  /** Empty unless they chose to add it, like the next. */
  phone: string;
  other: string;
}

/** What Lost & Found items and listings have in common. */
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

/** Each section's path, both in the app and in the API, and what's in it. */
export interface Sections {
  lnf: LostItem;
  listings: Listing;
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
  if (!(details.photo instanceof File)) return details;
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
