import { todayForInput } from '../api/posts';

/** Days as date inputs give them, such as 2026-12-31, in the phone's time. */
export const dayOf = (moment: Date | string) => todayForInput(new Date(moment));

/** The day `days` after a day such as 2026-12-31. */
export function addDays(day: string, days: number) {
  const [year, month, date] = day.split('-').map(Number);
  return todayForInput(new Date(year, month - 1, date + days));
}

/** Such as 2026-12, for a month. */
export const monthOf = (day: string) => day.slice(0, 7);

export function addMonths(month: string, months: number) {
  const [year, number] = month.split('-').map(Number);
  return todayForInput(new Date(year, number - 1 + months, 1)).slice(0, 7);
}

/** Such as "December 2026". */
export function formatMonth(month: string) {
  const [year, number] = month.split('-').map(Number);
  return new Date(year, number - 1, 1).toLocaleDateString('en-IN', { month: 'long', year: 'numeric' });
}

/**
 * The days to show for a month, a week to a row, from Monday. Days of the
 * months either side fill the first and last weeks.
 */
export function monthGrid(month: string): string[][] {
  const [year, number] = month.split('-').map(Number);
  const first = new Date(year, number - 1, 1);
  // Monday is 0.
  const start = addDays(todayForInput(first), -((first.getDay() + 6) % 7));
  const weeks: string[][] = [];
  let monday = start;
  do {
    const week = monday;
    weeks.push(Array.from({ length: 7 }, (_, index) => addDays(week, index)));
    monday = addDays(monday, 7);
  } while (monthOf(monday) === month);
  return weeks;
}

/** Such as "6:00 pm". */
export const formatClock = (moment: Date | string) =>
  new Date(moment).toLocaleTimeString('en-IN', { hour: 'numeric', minute: '2-digit' }).toLowerCase();

/** Such as "Fri, 12 Dec". */
export function formatDayName(day: string) {
  const [year, month, date] = day.split('-').map(Number);
  return new Date(year, month - 1, date).toLocaleDateString('en-IN', { weekday: 'short', day: 'numeric', month: 'short' });
}

/** Such as "Fri, 12 Dec, 6:00 pm – 8:00 pm", or across days. */
export function formatWhen(start: string, end: string) {
  const [first, last] = [dayOf(start), dayOf(end)];
  if (first === last) return `${formatDayName(first)}, ${formatClock(start)} – ${formatClock(end)}`;
  return `${formatDayName(first)}, ${formatClock(start)} – ${formatDayName(last)}, ${formatClock(end)}`;
}

/** The date and time inputs for a moment, in the phone's time. */
export function toInputs(moment: string) {
  const date = new Date(moment);
  const pad = (n: number) => String(n).padStart(2, '0');
  return { day: dayOf(date), time: `${pad(date.getHours())}:${pad(date.getMinutes())}` };
}

/** The moment that date and time inputs mean, or null if they aren't filled in. */
export function fromInputs(day: string, time: string): string | null {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(day) || !/^\d{2}:\d{2}$/.test(time)) return null;
  const moment = new Date(`${day}T${time}`);
  return Number.isNaN(moment.getTime()) ? null : moment.toISOString();
}
