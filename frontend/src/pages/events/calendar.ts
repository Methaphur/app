import type { Clashes, ClubEvent, Period } from '../../api/events';
import { addDays, dayOf } from '../../utils/dates';

/** The days each event is on. One that ends at midnight isn't on the next day. */
export function byDay(events: ClubEvent[]) {
  const days = new Map<string, ClubEvent[]>();
  for (const event of events) {
    const last = dayOf(new Date(new Date(event.end).getTime() - 1));
    for (let day = dayOf(event.start); day <= last; day = addDays(day, 1)) {
      days.set(day, [...(days.get(day) ?? []), event]);
    }
  }
  return days;
}

export const periodOn = (periods: Period[], day: string) =>
  periods.find((period) => period.first_day <= day && day <= period.last_day);

/** How a part of the academic calendar is shaded. Exams stand out most. */
export const periodColour = (period: Period) => (period.kind === 'exams' ? 'warning' : period.kind === 'holiday' ? 'success' : 'info');

/** Whether there's anything to ask about before posting. */
export const hasClashes = (clashes: Clashes | undefined) =>
  Boolean(clashes && (clashes.clashes.length > 0 || clashes.periods.some((period) => period.kind === 'exams')));
