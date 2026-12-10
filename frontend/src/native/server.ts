/**
 * Where the server is. The website and the server share an address. The
 * Android app is built with one, and follows the server if it moves: see
 * "Moving the server" in docs/agents/phase-4-launch.md.
 */

/** What GET /api/app/ answers. */
export interface AppInfo {
  /** The address apps should use: the server's own, or where it moved to. */
  server: string;
  /** The newest APK's version code, or 0. */
  latest_apk: number;
  apk_url: string;
}

const BUILT_IN = (import.meta.env.VITE_SERVER_URL ?? '').replace(/\/+$/, '');
const SAVED = 'niser-server';

const saved = () => (typeof localStorage === 'undefined' ? null : localStorage.getItem(SAVED));

/** Read once: a move saves the new address and reloads the app. */
export const SERVER = saved() ?? BUILT_IN;

export const saveServer = (address: string) => localStorage.setItem(SAVED, address);

/** Only a bare address, such as http://10.0.0.5:8080, and never a page elsewhere. */
const isAddress = (url: string) => /^https?:\/\/[^/?#\s]+$/.test(url);

export async function fetchAppInfo(server: string): Promise<AppInfo | null> {
  try {
    const response = await fetch(`${server}/api/app/`, { signal: AbortSignal.timeout(10_000) });
    if (!response.ok) return null;
    const info = await response.json();
    return typeof info?.server === 'string' ? info : null;
  } catch {
    // Mobile data, offline, or a Wi-Fi login page.
    return null;
  }
}

/**
 * Where to move to, if the server says it has moved and the new address agrees.
 * So a typo in the server's settings can't strand every phone.
 */
export async function findMove(
  current: string,
  info: AppInfo,
  ask: (server: string) => Promise<AppInfo | null> = fetchAppInfo,
): Promise<string | null> {
  const next = info.server.trim().replace(/\/+$/, '');
  if (!isAddress(next) || next === current) return null;
  const there = await ask(next);
  return there?.server.replace(/\/+$/, '') === next ? next : null;
}

/** Whether to offer the newer APK, given this app's version code. */
export const hasUpdate = (info: AppInfo | null, build: number, dismissed: number) =>
  !!info && info.apk_url !== '' && info.latest_apk > build && info.latest_apk > dismissed;
