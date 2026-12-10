import { App } from '@capacitor/app';
import CloseIcon from '@mui/icons-material/Close';
import Alert from '@mui/material/Alert';
import Button from '@mui/material/Button';
import IconButton from '@mui/material/IconButton';
import { useEffect, useState } from 'react';
import { Alerts } from '../native/alerts';
import { SERVER, fetchAppInfo, findMove, hasUpdate, saveServer, type AppInfo } from '../native/server';

const CACHE = 'niser-app-info';
const DISMISSED = 'niser-apk-dismissed';
const EVERY_MS = 6 * 60 * 60_000;

interface Cache {
  checked: number;
  info: AppInfo;
}

function readCache(): Cache | null {
  try {
    return JSON.parse(localStorage.getItem(CACHE) ?? 'null');
  } catch {
    return null;
  }
}

/** Ask the server, at most every few hours. Follow it if it has moved. */
async function check(): Promise<AppInfo | null> {
  const cache = readCache();
  if (cache && Date.now() - cache.checked < EVERY_MS) return cache.info;
  const info = await fetchAppInfo(SERVER);
  // Unreachable, such as on mobile data: try again next time.
  if (!info) return cache?.info ?? null;
  localStorage.setItem(CACHE, JSON.stringify({ checked: Date.now(), info }));

  const next = await findMove(SERVER, info);
  if (next) {
    // Alerts start again, with the new address, once the app reloads.
    await Alerts.stop().catch(() => {});
    localStorage.removeItem(CACHE);
    saveServer(next);
    window.location.reload();
    return null;
  }
  return info;
}

/** In the Android app: follows the server if it moves, and offers a newer APK. */
export default function AppUpdates() {
  const [info, setInfo] = useState<AppInfo | null>(null);
  const [build, setBuild] = useState(Infinity);
  const [dismissed, setDismissed] = useState(() => Number(localStorage.getItem(DISMISSED)) || 0);

  useEffect(() => {
    let current = true;
    check().then((found) => current && setInfo(found)).catch(() => {});
    App.getInfo()
      .then(({ build }) => current && setBuild(Number(build) || Infinity))
      .catch(() => {});
    return () => {
      current = false;
    };
  }, []);

  if (!info || !hasUpdate(info, build, dismissed)) return null;

  const dismiss = () => {
    localStorage.setItem(DISMISSED, String(info.latest_apk));
    setDismissed(info.latest_apk);
  };

  return (
    <Alert
      severity="info"
      action={
        <>
          <Button color="inherit" size="small" component="a" href={info.apk_url} target="_blank" rel="noreferrer">
            Get it
          </Button>
          <IconButton color="inherit" size="small" aria-label="Not now" onClick={dismiss}>
            <CloseIcon fontSize="small" />
          </IconButton>
        </>
      }
      sx={{ mb: 3, alignItems: 'center' }}
    >
      A new version of the app is out.
    </Alert>
  );
}
