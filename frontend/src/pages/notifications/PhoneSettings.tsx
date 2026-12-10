import Alert from '@mui/material/Alert';
import Button from '@mui/material/Button';
import FormControlLabel from '@mui/material/FormControlLabel';
import MenuItem from '@mui/material/MenuItem';
import Stack from '@mui/material/Stack';
import Switch from '@mui/material/Switch';
import TextField from '@mui/material/TextField';
import Typography from '@mui/material/Typography';
import { useMutation, useQuery } from '@tanstack/react-query';
import { formatTime } from '../../api/posts';
import { useAlertStore } from '../../datastore/alertStore';
import { Alerts } from '../../native/alerts';
import Section from './Section';

const INTERVALS = { 15: 'Every 15 minutes', 30: 'Every 30 minutes', 60: 'Every hour', 180: 'Every 3 hours' };

/** For alerts on this phone. Only in the Android app. */
export default function PhoneSettings() {
  const { on, minutes, change } = useAlertStore();
  // People can come back from Android's settings having changed something.
  const { data: status, refetch } = useQuery({
    queryKey: ['alert-status'],
    queryFn: () => Alerts.status(),
    staleTime: 0,
    refetchOnWindowFocus: 'always',
    refetchInterval: 5000,
  });
  const turnOn = useMutation({
    mutationFn: () => Alerts.ask(),
    onSuccess: ({ allowed }) => {
      if (allowed) change({ on: true });
    },
    onSettled: () => refetch(),
  });
  const check = useMutation({ mutationFn: () => Alerts.check(), onSettled: () => refetch() });
  const blocked = status?.allowed === false && (on || turnOn.isSuccess);

  return (
    <Section title="This phone" hint="Alerts come while the phone is on campus Wi-Fi, so they can be a while late.">
      <FormControlLabel
        control={<Switch checked={on} onChange={() => (on ? change({ on: false }) : turnOn.mutate())} />}
        label="Alerts on this phone"
      />
      {blocked && (
        <Alert severity="warning" action={<Button color="inherit" size="small" onClick={() => Alerts.openSettings()}>Settings</Button>}>
          Android is blocking alerts from this app.
        </Alert>
      )}
      {on && (
        <>
          <TextField
            select
            fullWidth
            size="small"
            label="How often to check"
            value={minutes}
            onChange={(event) => change({ minutes: Number(event.target.value) })}
          >
            {Object.entries(INTERVALS).map(([value, label]) => <MenuItem key={value} value={Number(value)}>{label}</MenuItem>)}
          </TextField>
          <Typography variant="body2" color="text.secondary">
            {status?.account === '' && "Not set up yet, as the server couldn't be reached. "}
            {status?.checked ? `Last checked ${formatTime(new Date(status.checked).toISOString())}.` : 'Not checked yet.'}
          </Typography>
          <Stack direction="row" useFlexGap sx={{ gap: 1, flexWrap: 'wrap' }}>
            <Button variant="outlined" disabled={check.isPending} onClick={() => check.mutate()}>Check now</Button>
            <Button variant="outlined" onClick={() => Alerts.showTest()}>Try an alert</Button>
            <Button variant="outlined" onClick={() => Alerts.openSettings()}>Sounds and vibration</Button>
          </Stack>
          <div>
            <Typography variant="body2" color="text.secondary">
              If alerts stop coming, your phone may be closing the app to save battery. Xiaomi, Realme, Oppo and Vivo phones
              often do. Allow it to run in the background.
            </Typography>
            <Button size="small" onClick={() => Alerts.openAppSettings()} sx={{ ml: -0.5 }}>Open the app's settings</Button>
          </div>
        </>
      )}
    </Section>
  );
}
