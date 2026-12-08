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
