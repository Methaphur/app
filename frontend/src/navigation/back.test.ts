import { expect, it } from 'vitest';
import { decideBack } from './back';

const at = { modal: false, panel: false, canGoBack: false, pathname: '/mess' };

it('closes a dialog or menu before anything else', () => {
  expect(decideBack({ ...at, modal: true, panel: true, canGoBack: true })).toBe('close-modal');
});

it('then closes an open part of the page', () => {
  expect(decideBack({ ...at, panel: true, canGoBack: true })).toBe('close-panel');
});

it('then goes back', () => {
  expect(decideBack({ ...at, canGoBack: true, pathname: '/careers/4' })).toBe('back');
});

it('then goes to the mess menu, and leaves from there', () => {
  expect(decideBack({ ...at, pathname: '/listings/2' })).toBe('home');
  expect(decideBack(at)).toBe('leave');
});
