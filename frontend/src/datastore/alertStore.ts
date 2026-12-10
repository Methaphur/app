import { create } from 'zustand';
import { persist } from 'zustand/middleware';

interface AlertStore {
  /** Whether whoever uses this phone wants alerts on it. */
  on: boolean;
  /** How often to check for them. */
  minutes: number;
  change: (changes: { on?: boolean; minutes?: number }) => void;
}

export const useAlertStore = create<AlertStore>()(
  persist(
    (set) => ({ on: false, minutes: 15, change: set }),
    { name: 'niser-alerts' },
  ),
);
