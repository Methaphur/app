import { api } from './client';

export interface Notification {
  id: number;
  kind: Kind;
  title: string;
  body: string;
  /** Where in the app it leads. */
  path: string;
  created: string;
  read: boolean;
}

export type Kind =
  | 'new_listing' | 'new_lnf' | 'new_opportunity' | 'new_event' | 'club_event' | 'event_changed' | 'event_soon' | 'deadline'
  | 'offer' | 'bid' | 'auction_over' | 'rival_bid' | 'ending_soon' | 'auction_news' | 'offer_news';

/** "phone" means in the app too. */
export type Level = 'off' | 'app' | 'phone';

export interface Preferences {
  levels: Record<Kind, Level>;
  /** None means all of them. */
  listing_categories: string[];
  listing_selling: 'any' | 'sale' | 'auction';
  listing_max_price: number | null;
  /** Separated by commas. None means anything. */
  listing_words: string;
  lnf_kind: 'any' | 'Lost' | 'Found';
  lnf_words: string;
  /** None means all of them. */
  opportunity_categories: string[];
  opportunity_words: string;
  rival_bids: 'every' | 'outbid';
  /** Such as 23:00:00. */
  quiet_from: string | null;
  quiet_to: string | null;
}

export type PreferenceChanges = Partial<Omit<Preferences, 'levels'>> & { levels?: Partial<Preferences['levels']> };

export const getNotifications = (page: number) =>
  api<{ results: Notification[]; next: string | null }>('GET', `notifications/?page=${page}`);

export const getUnread = () => api<{ count: number }>('GET', 'notifications/unread/');

/** All of them, unless told which. */
export const markRead = (ids?: number[]) => api('POST', 'notifications/read/', ids ? { ids } : {});

export const getPreferences = () => api<Preferences>('GET', 'notifications/preferences/');

export const changePreferences = (changes: PreferenceChanges) =>
  api<Preferences>('PATCH', 'notifications/preferences/', changes);

/** Whether you're told what happens to a listing. */
export const getFollow = (listing: number) => api<{ on: boolean }>('GET', `notifications/listings/${listing}/`);

export const setFollow = (listing: number, on: boolean) => api('PUT', `notifications/listings/${listing}/`, { on });

/** Lets this phone check for alerts. The token is good for nothing else. */
export const registerDevice = () => api<{ token: string }>('POST', 'notifications/device/');
