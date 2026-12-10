import { api } from './client';

export interface Person {
  name: string;
  email: string;
}

export interface Offer {
  id: number;
  /** In rupees. */
  amount: number;
  created: string;
  mine: boolean;
  /** Only the seller is told. */
  by: Person | null;
}

/** All of them for the seller, highest first. For anyone else, their own. */
export const getOffers = (listing: number) => api<Offer[]>('GET', `listings/${listing}/offers/`);

/** Replaces any offer you've made. The server checks that the amount is a number. */
export const makeOffer = (listing: number, amount: string) =>
  api('PUT', `listings/${listing}/offer/`, { amount });

export const withdrawOffer = (listing: number) => api('DELETE', `listings/${listing}/offer/`);

export const acceptOffer = (listing: number, { id, amount }: Offer) =>
  api('POST', `listings/${listing}/offers/${id}/accept/`, { amount });

export interface Auction {
  /** The smallest raise. */
  increment: number;
  /** Bidding this wins at once. */
  buyout: number | null;
  ends: string;
  /** When it ended, if it has. */
  closed: string | null;
  /** How many there are. */
  bids: number;
  highest: number | null;
  /** The least that can be bid. */
  next: number;
  /** Whether the highest bid is yours. */
  winning: boolean;
}

export type Bid = Offer;

/** Highest first. */
export const getBids = (listing: number) => api<Bid[]>('GET', `listings/${listing}/bids/`);

export const makeBid = (listing: number, amount: string) => api('POST', `listings/${listing}/bids/`, { amount });

/** Sells it to the highest bidder, unless told not to. */
export const closeAuction = (listing: number, sell: boolean) => api('POST', `listings/${listing}/close/`, { sell });

export type ReopenBids = 'keep' | 'drop_highest' | 'clear';

export const reopenAuction = (listing: number, minutes: number, bids: ReopenBids) =>
  api('POST', `listings/${listing}/reopen/`, { minutes, bids });

export const DURATION_UNITS = { minutes: 1, hours: 60, days: 24 * 60 };

export interface Duration {
  amount: string;
  unit: string;
}

/** NaN if it isn't a number, which the server then rejects. */
export const toMinutes = ({ amount, unit }: Duration) =>
  Number(amount) * DURATION_UNITS[unit as keyof typeof DURATION_UNITS];

/** Such as "3 h 5 min". */
export function formatTimeLeft(ms: number) {
  const seconds = Math.max(0, Math.floor(ms / 1000));
  const parts: [number, string][] = [
    [Math.floor(seconds / 86400), 'd'], [Math.floor(seconds / 3600) % 24, 'h'], [Math.floor(seconds / 60) % 60, 'min'], [seconds % 60, 's'],
  ];
  const first = parts.findIndex(([n]) => n > 0);
  if (first < 0) return '0 s';
  return parts.slice(first, first + 2).filter(([n]) => n > 0).map(([n, unit]) => `${n} ${unit}`).join(' ');
}
