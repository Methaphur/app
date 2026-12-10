import { describe, expect, it } from 'vitest';
import { formatTimeLeft, toMinutes } from './trading';

describe('formatTimeLeft', () => {
  it.each([
    [-5000, '0 s'],
    [999, '0 s'],
    [59_000, '59 s'],
    [250_000, '4 min 10 s'],
    [3_600_000, '1 h'],
    [3_600_000 + 5000, '1 h'],
    [11_100_000, '3 h 5 min'],
    [2 * 86_400_000 + 3 * 3_600_000 + 60_000, '2 d 3 h'],
  ])('%i ms is %s', (ms, expected) => expect(formatTimeLeft(ms)).toBe(expected));
});

it('toMinutes', () => {
  expect(toMinutes({ amount: '2', unit: 'days' })).toBe(2880);
  expect(toMinutes({ amount: 'x', unit: 'hours' })).toBeNaN();
});
