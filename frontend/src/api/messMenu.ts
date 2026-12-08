/*
 * The mess menu comes from a Google Sheet that the mess team fills in with a
 * form. Based on https://github.com/sdgniser/messmenu, which is
 * Copyright (c) 2025 Harisankar Binod, under the MIT License.
 */
import Papa from 'papaparse';

const CSV_URL =
  'https://docs.google.com/spreadsheets/d/e/2PACX-1vTteP2NIiGzPK3qMd5j9JIW9ao9K-WqSG17mtg6yYerMx6D0jAhps9HzylBk8thkYfZKpusRLayRzOd/pub?gid=814693963&single=true&output=csv';

const CACHE_KEY = 'niser-mess-menu';

export const DAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'] as const;
export const MEALS = ['Breakfast', 'Lunch', 'Snacks', 'Dinner'] as const;

export type Day = (typeof DAYS)[number];
export type Meal = (typeof MEALS)[number];

export interface MessMenu {
  days: Partial<Record<Day, Record<Meal, string[]>>>;
  /** When the mess team last filled in the form. */
  updated: Date | null;
}

export function today(now = new Date()): Day {
  return DAYS[(now.getDay() + 6) % 7];
}

/** "Dal, Roti / Plain / Butter, Curd." is three dishes. */
function parseDishes(cell: string | undefined): string[] {
  return (cell ?? '')
    .split(',')
    .map((dish) => dish.trim().replace(/\.$/, ''))
    .filter(Boolean);
}

/** The sheet's dates look like "9/17/2025 9:43:24", with the month first. */
function parseTimestamp(cell: string | undefined): Date | null {
  const parts = /^(\d+)\/(\d+)\/(\d+) (\d+):(\d+)/.exec(cell?.trim() ?? '');
  if (!parts) return null;
  const [month, day, year, hour, minute] = parts.slice(1).map(Number);
  return new Date(year, month - 1, day, hour, minute);
}

export function parseMenu(csv: string): MessMenu {
  const { data, meta } = Papa.parse<Record<string, string>>(csv.trim(), {
    header: true,
    skipEmptyLines: true,
  });
  if (!meta.fields?.includes('Day')) throw new Error('This is not a mess menu.');

  const menu: MessMenu = { days: {}, updated: null };
  for (const row of data) {
    const day = DAYS.find((name) => name === row.Day?.trim());
    if (!day) continue;
    // If a day was filled in twice, the later row corrects the earlier one.
    menu.days[day] = {
      Breakfast: parseDishes(row.Breakfast),
      Lunch: parseDishes(row.Lunch),
      Snacks: parseDishes(row.Snacks),
      Dinner: parseDishes(row.Dinner),
    };
    const time = parseTimestamp(row.Timestamp);
    if (time && (!menu.updated || time > menu.updated)) menu.updated = time;
  }
  return menu;
}

/** The menu is for one week, so one filled in over a week ago is probably old. */
export function isOutdated(menu: MessMenu, now = new Date()): boolean {
  return menu.updated !== null && now.getTime() - menu.updated.getTime() > 7 * 24 * 60 * 60 * 1000;
}

export async function fetchMenu(): Promise<MessMenu> {
  const response = await fetch(CSV_URL, { signal: AbortSignal.timeout(15_000) });
  if (!response.ok) throw new Error(`The menu returned ${response.status}.`);
  const csv = await response.text();
  const menu = parseMenu(csv);
  try {
    localStorage.setItem(CACHE_KEY, csv);
  } catch {
    // Storage is full or turned off. The menu still works online.
  }
  return menu;
}

/** The last menu this device saw, for when it's offline. */
export function savedMenu(): MessMenu | undefined {
  try {
    const csv = localStorage.getItem(CACHE_KEY);
    return csv ? parseMenu(csv) : undefined;
  } catch {
    return undefined;
  }
}
