import { useNavigate } from 'react-router-dom';
import { create } from 'zustand';
import { EMPTY, pastPages, previous, record, type Action, type History } from './history';

interface NavStore {
  history: History;
  /** Where to go once going back has finished. */
  then: string | null;
  record: (action: Action, index: number, pathname: string) => void;
  setThen: (then: string | null) => void;
}

export const useNavStore = create<NavStore>()((set) => ({
  history: EMPTY,
  then: null,
  record: (action, index, pathname) => set((state) => ({ history: record(state.history, action, index, pathname) })),
  setThen: (then) => set({ then }),
}));

/** React-router's index for the current entry of the browser's history. */
export function historyIndex(): number {
  const index = (window.history.state as { idx?: unknown } | null)?.idx;
  return typeof index === 'number' ? index : 0;
}

/**
 * Leaving a page for `path`: back, if that's where it was reached from, so
 * that `path` is as it was left. Otherwise in place of this page.
 */
export function useGoBack() {
  const navigate = useNavigate();
  return (path: string) => {
    if (previous(useNavStore.getState().history) === path) navigate(-1);
    else navigate(path, { replace: true });
  };
}

/** Leaving the pages that `test` picks out, such as logging in, for `path`. */
export function useLeave() {
  const navigate = useNavigate();
  return (test: (pathname: string) => boolean, path: string) => {
    const { history, setThen } = useNavStore.getState();
    const { steps, below } = pastPages(history, test);
    if (steps === 0 || below === undefined) {
      navigate(path, { replace: true });
      return;
    }
    if (below !== path) setThen(path);
    navigate(-steps);
  };
}
