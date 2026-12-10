import { useQueryClient } from '@tanstack/react-query';
import { useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { serverUrl } from '../api/client';
import { markRead, registerDevice } from '../api/notifications';
import { useAlertStore } from '../datastore/alertStore';
import { useAuthStore } from '../datastore/authStore';
import { Alerts, isAlertPath } from '../native/alerts';

/** In the Android app, keeps alerts in step with who's logged in, and opens those that are tapped. */
export default function AlertManager() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const token = useAuthStore((state) => state.session?.token);
  const userId = useAuthStore((state) => state.session?.user.id);
  const { on, minutes } = useAlertStore();

  useEffect(() => {
    let current = true;
    const update = async () => {
      if (!on || userId === undefined || token === undefined) {
        await Alerts.stop();
        return;
      }
      // Logging in again makes the old device useless. This much of the token gives nothing away.
      const account = `${userId}-${token.slice(0, 8)}`;
      if ((await Alerts.status()).account !== account) {
        const device = await registerDevice();
        if (!current) return;
        await Alerts.start({ account, server: serverUrl(''), token: device.token });
      }
      if (current) await Alerts.schedule({ minutes });
    };
    // If the server can't be reached, then the next time the app opens.
    update()
      .catch((error) => console.warn('Could not set up alerts', error))
      .finally(() => queryClient.invalidateQueries({ queryKey: ['alert-status'] }));
    return () => {
      current = false;
    };
  }, [on, minutes, token, userId, queryClient]);

  useEffect(() => {
    const listener = Alerts.addListener('open', ({ path, id }) => {
      if (!isAlertPath(path)) return;
      navigate(path);
      if (id > 0) markRead([id]).catch(() => {}).then(() => queryClient.invalidateQueries({ queryKey: ['notifications'] }));
    });
    return () => {
      listener.then((handle) => handle.remove());
    };
  }, [navigate, queryClient]);

  return null;
}
