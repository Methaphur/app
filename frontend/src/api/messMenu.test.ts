import { describe, expect, it } from 'vitest';
import { isOutdated, parseMenu, today } from './messMenu';

const HEADER = 'Timestamp,Day,Breakfast,Lunch,Snacks,Dinner';

describe('parseMenu', () => {
  it('reads a row from the real sheet', () => {
    const menu = parseMenu(
      `${HEADER}\r\n12/7/2026 14:47:35,Monday,"Idli Sambhar, Fruit / Egg.","Veg Handi, Roti / Plain / Butter, Curd.",,"Dal, Bati"`,
    );
    expect(menu.days).toEqual({
      Monday: {
        Breakfast: ['Idli Sambhar', 'Fruit / Egg'],
        Lunch: ['Veg Handi', 'Roti / Plain / Butter', 'Curd'],
        Snacks: [],
        Dinner: ['Dal', 'Bati'],
      },
    });
    expect(menu.updated).toEqual(new Date(2026, 11, 7, 14, 47));
  });

  it('uses the later row when a day was filled in twice', () => {
    const menu = parseMenu(
      `${HEADER}\n12/7/2026 9:00:00,Monday,Poha,,,\n12/8/2026 9:00:00,Monday,Upma,,,`,
    );
    expect(menu.days.Monday?.Breakfast).toEqual(['Upma']);
    expect(menu.updated).toEqual(new Date(2026, 11, 8, 9, 0));
  });

  it('skips rows without a real day', () => {
    expect(parseMenu(`${HEADER}\n,,Poha,,,\n,Someday,Poha,,,\n, Friday ,Poha,,,`).days).toHaveProperty('Friday');
    expect(Object.keys(parseMenu(`${HEADER}\n,,Poha,,,\n,Someday,Poha,,,`).days)).toEqual([]);
  });

  it('accepts a sheet that has been cleared for the week', () => {
    expect(parseMenu(HEADER)).toEqual({ days: {}, updated: null });
  });

  it('rejects anything else, such as a login page', () => {
    expect(() => parseMenu('<!doctype html><title>Log in</title>')).toThrow();
    expect(() => parseMenu('')).toThrow();
  });
});

describe('today', () => {
  it('starts the week on Monday', () => {
    expect(today(new Date(2026, 11, 7))).toBe('Monday');
    expect(today(new Date(2026, 11, 13))).toBe('Sunday');
  });
});

describe('isOutdated', () => {
  const menu = { days: {}, updated: new Date(2026, 11, 7, 14, 47) };

  it('allows a menu its whole week', () => {
    expect(isOutdated(menu, new Date(2026, 11, 13, 23, 59))).toBe(false);
    expect(isOutdated(menu, new Date(2026, 11, 15))).toBe(true);
  });

  it('says nothing about a menu without a date', () => {
    expect(isOutdated({ days: {}, updated: null })).toBe(false);
  });
});
