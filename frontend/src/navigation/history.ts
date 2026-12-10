/**
 * The app's own record of the browser history, so that it can tell what going
 * back would lead to. The browser won't say.
 *
 * Entries are kept at react-router's index for them. After a reload, those
 * below the current one are unknown.
 */
export interface History {
  entries: (string | undefined)[];
  index: number;
}

export type Action = 'PUSH' | 'REPLACE' | 'POP';

export const EMPTY: History = { entries: [], index: 0 };

/** The history after a navigation to `pathname`, at react-router's `index`. */
export function record(history: History, action: Action, index: number, pathname: string): History {
  // Anything after a new page can no longer be reached.
  const entries = action === 'PUSH' ? history.entries.slice(0, index) : [...history.entries];
  entries[index] = pathname;
  return { entries, index };
}

/** The page that going back would lead to, if it's known. */
export function previous({ entries, index }: History): string | undefined {
  return index > 0 ? entries[index - 1] : undefined;
}

/** Whether there's a page of this app to go back to. */
export function canGoBack({ index }: History): boolean {
  return index > 0;
}

/**
 * How far back to go to leave all the pages on top that `test` picks out,
 * and the page that leads to, if it's known.
 */
export function pastPages({ entries, index }: History, test: (pathname: string) => boolean) {
  let steps = 0;
  while (index - steps >= 0 && entries[index - steps] !== undefined && test(entries[index - steps]!)) steps++;
  return { steps, below: index - steps >= 0 ? entries[index - steps] : undefined };
}
