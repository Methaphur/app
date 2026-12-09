import { describe, expect, it } from 'vitest';
import { canGoBack, EMPTY, pastPages, previous, record, type Action } from './history';

function walk(...steps: [Action, number, string][]) {
  return steps.reduce((history, [action, index, pathname]) => record(history, action, index, pathname), EMPTY);
}

describe('record', () => {
  it('follows pushes, replaces and going back', () => {
    const history = walk(['POP', 0, '/mess'], ['PUSH', 1, '/careers'], ['PUSH', 2, '/careers/4'], ['REPLACE', 2, '/careers/5']);
    expect(history).toEqual({ entries: ['/mess', '/careers', '/careers/5'], index: 2 });
    expect(previous(history)).toBe('/careers');

    const back = record(history, 'POP', 1, '/careers');
    expect(back.index).toBe(1);
    expect(previous(back)).toBe('/mess');
  });

  it('forgets the pages after a new one', () => {
    const history = walk(['POP', 0, '/mess'], ['PUSH', 1, '/lnf'], ['PUSH', 2, '/lnf/3'], ['POP', 1, '/lnf'], ['PUSH', 2, '/lnf/new']);
    expect(history.entries).toEqual(['/mess', '/lnf', '/lnf/new']);
  });

  it("doesn't know what's behind a reloaded page", () => {
    const history = walk(['POP', 3, '/listings/9']);
    expect(canGoBack(history)).toBe(true);
    expect(previous(history)).toBeUndefined();
  });

  it('starts with nothing to go back to', () => {
    const history = walk(['POP', 0, '/mess']);
    expect(canGoBack(history)).toBe(false);
    expect(previous(history)).toBeUndefined();
  });
});

describe('pastPages', () => {
  const isAuth = (pathname: string) => ['/login', '/signup'].includes(pathname);

  it('counts the pages to leave and finds the one below', () => {
    const history = walk(['POP', 0, '/mess'], ['PUSH', 1, '/more'], ['PUSH', 2, '/login'], ['PUSH', 3, '/signup']);
    expect(pastPages(history, isAuth)).toEqual({ steps: 2, below: '/more' });
  });

  it("says when there's nothing known below", () => {
    expect(pastPages(walk(['POP', 0, '/login']), isAuth)).toEqual({ steps: 1, below: undefined });
    expect(pastPages(walk(['POP', 4, '/login']), isAuth)).toEqual({ steps: 1, below: undefined });
  });
});
