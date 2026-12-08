import { describe, expect, it } from 'vitest';
import { daysUntil, encodeDetails, formatDay, formatDeadline, formatPrice, todayForInput } from './posts';

describe('encodeDetails', () => {
  it('uses a form to send a photo', () => {
    const photo = new File(['x'], 'a.jpg');
    const form = encodeDetails({ title: 'Lamp', sold: false, gone: null, photo }) as FormData;
    expect(form).toBeInstanceOf(FormData);
    expect(form.get('title')).toBe('Lamp');
    expect(form.get('sold')).toBe('false');
    expect(form.get('photo')).toBeInstanceOf(File);
    expect(form.has('gone')).toBe(false);
  });

  it('can say that a photo is removed', () => {
    expect(encodeDetails({ photo: null })).toEqual({ photo: null });
  });
});

describe('formatPrice', () => {
  it('groups digits as India does', () => {
    expect(formatPrice(250000)).toBe('₹2,50,000');
  });

  it('says when something is free', () => {
    expect(formatPrice(0)).toBe('Free');
  });
});

it('todayForInput gives the local day', () => {
  expect(todayForInput(new Date(2026, 0, 5, 1, 0))).toBe('2026-01-05');
});

it('daysUntil counts days, whatever the time', () => {
  for (const hour of [0, 12, 23]) {
    const now = new Date(2026, 11, 30, hour, 59);
    expect(daysUntil('2026-12-29', now)).toBe(-1);
    expect(daysUntil('2026-12-30', now)).toBe(0);
    expect(daysUntil('2027-01-02', now)).toBe(3);
  }
});

it('formatDeadline says when it is soon', () => {
  const now = new Date(2026, 11, 30, 12);
  const suffix = (date: string) => formatDeadline(date, now).replace(formatDay(date), '');
  expect(suffix('2026-12-29')).toBe(' (over)');
  expect(suffix('2026-12-30')).toBe(' (today)');
  expect(suffix('2026-12-31')).toBe(' (tomorrow)');
  expect(suffix('2027-01-04')).toBe(' (in 5 days)');
  expect(suffix('2027-02-01')).toBe('');
});
