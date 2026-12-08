import { create } from 'zustand';
import { persist } from 'zustand/middleware';

export interface User {
  id: number;
  name: string;
  email: string;
}

export interface Session {
  token: string;
  user: User;
}

interface AuthStore {
  session: Session | null;
  setSession: (session: Session | null) => void;
}

export const useAuthStore = create<AuthStore>()(
  persist(
    (set) => ({
      session: null,
      setSession: (session) => set({ session }),
    }),
    { name: 'niser-session' },
  ),
);
