import { App } from '@capacitor/app';
import { Capacitor } from '@capacitor/core';
import { SERVER } from '../native/server';
import { addDays, dayOf, monthOf } from './dates';

/**
 * Counts how many people use the app and each section, without saying who.
 * This phone or browser remembers which day, week and month it has been counted
 * in, and the server only learns that one more person used a section in them.
 */

const SAVED = 'niser-usage';
const PERIODS = ['day', 'week', 'month'] as const;
type Period = (typeof PERIODS)[number];

const SECTIONS = ['mess', 'archive', 'lnf', 'listings', 'careers', 'events', 'notifications', 'more'];

/** The section a page is in, or null for pages that aren't counted, such as logging in. */
export function sectionOf(pathname: string): string | null {
  const first = pathname.split('/')[1];
  return SECTIONS.includes(first) ? first : null;
}

/** Each period's name for a day, such as 2026-12-11, its Monday, and 2026-12. */
export function periodsOf(day: string): Record<Period, string> {
  const [year, month, date] = day.split('-').map(Number);
  const weekday = (new Date(year, month - 1, date).getDay() + 6) % 7;
  return { day, week: addDays(day, -weekday), month: monthOf(day) };
}

type Saved = Record<string, Partial<Record<Period, string>>>;

function read(): Saved {
  try {
    return JSON.parse(localStorage.getItem(SAVED) ?? '{}') ?? {};
  } catch {
    return {};
  }
}

/** The periods each of the app and the section haven't been counted in yet. */
export function unsent(saved: Saved, section: string, day: string): Record<string, Period[]> {
  const now = periodsOf(day);
  const due: Record<string, Period[]> = {};
  for (const name of ['app', section]) {
    const periods = PERIODS.filter((period) => saved[name]?.[period] !== now[period]);
    if (periods.length) due[name] = periods;
  }
  return due;
}

const sending = new Set<string>();

/** Counts this page's section, if it hasn't been yet in this day, week or month. */
export async function reportUse(pathname: string) {
  const section = sectionOf(pathname);
  if (!section || sending.has(section)) return;
  const day = dayOf(new Date());
  const sections = unsent(read(), section, day);
  if (!Object.keys(sections).length) return;

  sending.add(section);
  try {
    const platform = Capacitor.getPlatform() === 'android' ? 'android' : 'web';
    const version = platform === 'android' ? await App.getInfo().then(({ build }) => build, () => '') : '';
    // Not through api(), which would send who's logged in.
    const response = await fetch(`${SERVER}/api/app/seen/`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ platform, version, sections }),
      signal: AbortSignal.timeout(20_000),
    });
    if (!response.ok) return;
    // Only once it's counted: on mobile data, it's counted when the server's next reached.
    const saved = read();
    const now = periodsOf(day);
    for (const [name, periods] of Object.entries(sections)) {
      saved[name] = { ...saved[name], ...Object.fromEntries(periods.map((period) => [period, now[period]])) };
    }
    localStorage.setItem(SAVED, JSON.stringify(saved));
  } catch {
    // Unreachable or too many: try again on the next page.
  } finally {
    sending.delete(section);
  }
}
