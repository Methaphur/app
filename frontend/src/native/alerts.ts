import { Capacitor, registerPlugin, type PluginListenerHandle } from '@capacitor/core';

interface Status {
  /** Whose alerts they are. Empty if they're off. */
  account: string;
  /** When it last reached the server, in milliseconds, or 0. */
  checked: number;
  /** Whether Android lets us show them. */
  allowed: boolean;
}

/** Its other half is AlertsPlugin.java. */
interface AlertsPlugin {
  status(): Promise<Status>;
  start(options: { account: string; server: string; token: string }): Promise<void>;
  schedule(options: { minutes: number }): Promise<void>;
  stop(): Promise<void>;
  check(): Promise<void>;
  showTest(): Promise<void>;
  ask(): Promise<{ allowed: boolean }>;
  openSettings(): Promise<void>;
  openAppSettings(): Promise<void>;
  addListener(event: 'open', listener: (alert: { path: string; id: number }) => void): Promise<PluginListenerHandle>;
}

export const Alerts = registerPlugin<AlertsPlugin>('Alerts');

/** Whether this is the Android app, which can show alerts while it's closed. */
export const HAS_ALERTS = Capacitor.getPlatform() === 'android';

/** Any app on the phone can ask ours to open a page, so only allow these. */
export const isAlertPath = (path: string) => /^\/((listings|lnf|careers|events)\/\d+|notifications)$/.test(path);
