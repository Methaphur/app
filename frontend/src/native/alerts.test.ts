import { expect, it } from 'vitest';
import { isAlertPath } from './alerts';

it('isAlertPath only allows pages that alerts lead to', () => {
  for (const path of ['/listings/12', '/lnf/3', '/careers/4', '/notifications']) expect(isAlertPath(path)).toBe(true);
  for (const path of ['/listings/12/edit', '//evil.com', 'https://evil.com', '/more', '/lnf/x', '/careers/new', '', '/notifications\n']) {
    expect(isAlertPath(path)).toBe(false);
  }
});
