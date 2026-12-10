import { useEffect, useRef } from 'react';

export const HOME = '/mess';

export type BackStep = 'close-modal' | 'close-panel' | 'back' | 'home' | 'leave';

interface Situation {
  /** Whether a dialog or menu is open. */
  modal: boolean;
  /** Whether part of the page that back should close, such as a form, is open. */
  panel: boolean;
  canGoBack: boolean;
  pathname: string;
}

/** What Android's back button should do. */
export function decideBack({ modal, panel, canGoBack, pathname }: Situation): BackStep {
  if (modal) return 'close-modal';
  if (panel) return 'close-panel';
  if (canGoBack) return 'back';
  if (pathname !== HOME) return 'home';
  return 'leave';
}

/** The open dialog or menu on top, if any. */
export function topModal(): HTMLElement | null {
  const open = [...document.querySelectorAll<HTMLElement>('.MuiModal-root:not(.MuiModal-hidden)')];
  return open[open.length - 1] ?? null;
}

/** Closes a dialog or menu as Escape does, which they all already handle. */
export function closeModal(modal: HTMLElement) {
  modal.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', code: 'Escape', bubbles: true, cancelable: true }));
}

// The latest panel to open is the first to close.
const panels: { close: () => void }[] = [];

/** Closes the latest panel that asked to be, if any. */
export function closePanel(): boolean {
  const panel = panels[panels.length - 1];
  panel?.close();
  return panel !== undefined;
}

export function hasPanel(): boolean {
  return panels.length > 0;
}

/** While `open`, Android's back button calls `close` instead of leaving the page. */
export function useBackHandler(open: boolean, close: () => void) {
  const latest = useRef(close);
  useEffect(() => {
    latest.current = close;
  });
  useEffect(() => {
    if (!open) return;
    const panel = { close: () => latest.current() };
    panels.push(panel);
    return () => {
      panels.splice(panels.indexOf(panel), 1);
    };
  }, [open]);
}
