import { expect, it } from 'vitest';
import { googleCalendarUrl, whereOf, type ClubEvent } from './events';

const EVENT = {
  title: 'Intro to Rust', start: '2026-12-12T12:30:00Z', end: '2026-12-12T14:30:00Z', description: 'Bring a laptop.',
  link: 'https://example.com', club_name: 'Coding Club', venue_name: 'LH1', place: 'Room 2',
} as ClubEvent;

it('fills in Google Calendar', () => {
  const url = new URL(googleCalendarUrl(EVENT));
  expect(url.origin + url.pathname).toBe('https://calendar.google.com/calendar/render');
  expect(url.searchParams.get('action')).toBe('TEMPLATE');
  expect(url.searchParams.get('text')).toBe('Intro to Rust');
  expect(url.searchParams.get('dates')).toBe('20261212T123000Z/20261212T143000Z');
  expect(url.searchParams.get('details')).toBe('Bring a laptop.\n\nhttps://example.com\n\nCoding Club');
  expect(url.searchParams.get('location')).toBe('LH1, Room 2');
});

it('says where an event is', () => {
  expect(whereOf({ venue_name: null, place: 'Football ground' })).toBe('Football ground');
  expect(whereOf({ venue_name: 'LH1', place: '' })).toBe('LH1');
});
