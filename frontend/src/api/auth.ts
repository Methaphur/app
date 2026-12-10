import { useAuthStore, type Session, type User } from '../datastore/authStore';
import { api } from './client';

interface SignupDetails {
  name: string;
  email: string;
  password: string;
}

interface ResetDetails {
  email: string;
  password: string;
}

async function startSession(request: Promise<Session>) {
  useAuthStore.getState().setSession(await request);
}

export const login = (details: { email: string; password: string }) =>
  startSession(api('POST', 'auth/login/', details));

export const requestSignupCode = (details: SignupDetails) => api('POST', 'auth/signup/', details);

export const confirmSignup = (details: SignupDetails & { code: string }) =>
  startSession(api('POST', 'auth/signup/confirm/', details));

export const requestResetCode = (email: string) => api('POST', 'auth/reset/', { email });

export const confirmReset = (details: ResetDetails & { code: string }) =>
  startSession(api('POST', 'auth/reset/confirm/', details));

export async function logout() {
  // Send the request while there's a token, but don't make anyone wait for it.
  api('POST', 'auth/logout/').catch(() => {});
  useAuthStore.getState().setSession(null);
}

export interface Me extends User {
  /** The year they joined NISER, if they've said. */
  batch: number | null;
  /** Their school's abbreviation, or "". */
  school: string;
}

export const getMe = () => api<Me>('GET', 'auth/me/');

export const updateProfile = (changes: { batch?: number | null; school?: string }) =>
  api<Me>('PATCH', 'auth/me/', changes);
