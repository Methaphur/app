import { describe, expect, it } from 'vitest';
import { encodeDetails, formatPrice, todayForInput } from './posts';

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
