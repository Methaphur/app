import DarkIcon from '@mui/icons-material/DarkModeOutlined';
import LightIcon from '@mui/icons-material/LightModeOutlined';
import SystemIcon from '@mui/icons-material/SettingsBrightnessOutlined';
import Stack from '@mui/material/Stack';
import { useColorScheme } from '@mui/material/styles';
import ToggleButton from '@mui/material/ToggleButton';
import ToggleButtonGroup from '@mui/material/ToggleButtonGroup';
import Typography from '@mui/material/Typography';
import { useEffect } from 'react';
import { BACKGROUNDS } from '../theme';

type Mode = 'system' | 'light' | 'dark';

const CHOICES: { mode: Mode; label: string; icon: JSX.Element }[] = [
  { mode: 'system', label: 'System', icon: <SystemIcon fontSize="small" /> },
  { mode: 'light', label: 'Light', icon: <LightIcon fontSize="small" /> },
  { mode: 'dark', label: 'Dark', icon: <DarkIcon fontSize="small" /> },
];

/** Light, dark, or whatever the phone or computer is set to. MUI remembers the choice. */
export default function ThemeChoice() {
  const { mode, setMode } = useColorScheme();
  return (
    <Stack spacing={1}>
      <Typography variant="h2" id="theme-choice">Appearance</Typography>
      <ToggleButtonGroup
        exclusive
        size="small"
        value={mode ?? 'system'}
        // Pressing the chosen one again gives null, which changes nothing.
        onChange={(_, chosen: Mode | null) => chosen && setMode(chosen)}
        aria-labelledby="theme-choice"
        sx={{ alignSelf: 'start' }}
      >
        {CHOICES.map(({ mode: each, label, icon }) => (
          <ToggleButton key={each} value={each} sx={{ gap: 0.75, px: 1.5 }}>
            {icon}
            {label}
          </ToggleButton>
        ))}
      </ToggleButtonGroup>
    </Stack>
  );
}

/**
 * Colours the browser's own bar to match the theme in use. index.html colours it
 * by the system's setting, which is wrong once someone chooses otherwise.
 */
export function ThemeColor() {
  const { colorScheme } = useColorScheme();
  useEffect(() => {
    if (colorScheme !== 'light' && colorScheme !== 'dark') return;
    const colour = BACKGROUNDS[colorScheme];
    document.querySelectorAll('meta[name="theme-color"]').forEach((meta) => meta.setAttribute('content', colour));
  }, [colorScheme]);
  return null;
}
