import { describe, expect, it } from 'vitest';
import { periodsOf, sectionOf, unsent } from './usage';

describe('usage counts', () => {
  it('knows which section a page is in', () => {
    expect(sectionOf('/mess')).toBe('mess');
    expect(sectionOf('/archive/PHY303/2025-spring')).toBe('archive');
    expect(sectionOf('/events/clubs')).toBe('events');
    expect(sectionOf('/login')).toBeNull();
    expect(sectionOf('/signup')).toBeNull();
    expect(sectionOf('/')).toBeNull();
  });

  it('names the day, its Monday and the month', () => {
    // 2026-12-11 is a Friday; 2027-01-03 is a Sunday.
    expect(periodsOf('2026-12-11')).toEqual({ day: '2026-12-11', week: '2026-12-07', month: '2026-12' });
    expect(periodsOf('2027-01-03')).toEqual({ day: '2027-01-03', week: '2026-12-28', month: '2027-01' });
    expect(periodsOf('2026-12-07').week).toBe('2026-12-07');
  });

  it('only sends periods not yet counted', () => {
    expect(unsent({}, 'mess', '2026-12-11')).toEqual({
      app: ['day', 'week', 'month'], mess: ['day', 'week', 'month'],
    });
    const counted = { day: '2026-12-11', week: '2026-12-07', month: '2026-12' };
    expect(unsent({ app: counted, mess: counted }, 'mess', '2026-12-11')).toEqual({});
    expect(unsent({ app: counted, mess: counted }, 'archive', '2026-12-11')).toEqual({
      archive: ['day', 'week', 'month'],
    });
    // The next day, in the same week and month.
    expect(unsent({ app: counted, mess: counted }, 'mess', '2026-12-12')).toEqual({ app: ['day'], mess: ['day'] });
  });
});
