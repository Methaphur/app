import { describe, expect, it } from 'vitest';
import { addDays, addMonths, formatClock, formatWhen, fromInputs, monthGrid, toInputs } from './dates';

describe('days and months', () => {
  it('counts across months and years', () => {
    expect(addDays('2026-12-30', 3)).toBe('2027-01-02');
    expect(addDays('2027-03-01', -1)).toBe('2027-02-28');
    expect(addMonths('2026-12', 1)).toBe('2027-01');
    expect(addMonths('2027-01', -1)).toBe('2026-12');
  });

  it('lays out a month from Monday', () => {
    // December 2026 starts on a Tuesday and ends on a Thursday.
    const weeks = monthGrid('2026-12');
    expect(weeks.length).toBe(5);
    expect(weeks[0][0]).toBe('2026-11-30');
    expect(weeks[0][1]).toBe('2026-12-01');
    expect(weeks[4][6]).toBe('2027-01-03');
    expect(weeks.every((week) => week.length === 7)).toBe(true);
    // February 2027 starts on a Monday and ends on a Sunday.
    expect(monthGrid('2027-02').map((week) => week[0])).toEqual(['2027-02-01', '2027-02-08', '2027-02-15', '2027-02-22']);
  });
});

describe('times', () => {
  it('goes to and from inputs in local time', () => {
    const moment = fromInputs('2026-12-12', '18:30');
    expect(moment).not.toBeNull();
    expect(toInputs(moment!)).toEqual({ day: '2026-12-12', time: '18:30' });
    expect(fromInputs('2026-12-12', '')).toBeNull();
    expect(fromInputs('', '18:30')).toBeNull();
  });

  it('says when an event is', () => {
    const start = fromInputs('2026-12-12', '18:00')!;
    expect(formatClock(start)).toBe('6:00 pm');
    expect(formatWhen(start, fromInputs('2026-12-12', '20:00')!)).toBe('Sat, 12 Dec, 6:00 pm – 8:00 pm');
    expect(formatWhen(start, fromInputs('2026-12-14', '13:00')!)).toBe('Sat, 12 Dec, 6:00 pm – Mon, 14 Dec, 1:00 pm');
  });
});
