import { createTheme } from '@mui/material/styles';

/** Each scheme's page colour, which index.html also gives the browser's bar. */
export const BACKGROUNDS = { light: '#FAF7F3', dark: '#14110E' } as const;

// NISER orange is #F7941D. It's too pale to read on white, so the light theme
// uses a darker shade of it.
export const theme = createTheme({
  // A class on <html>, rather than the system's setting alone, so that people can
  // choose light or dark on the You page. index.html sets it before the app starts.
  cssVariables: { colorSchemeSelector: 'class' },
  colorSchemes: {
    light: {
      palette: {
        primary: { main: '#A84B00' },
        background: { default: BACKGROUNDS.light, paper: '#FFFFFF' },
      },
    },
    dark: {
      palette: {
        primary: { main: '#F7941D' },
        background: { default: BACKGROUNDS.dark, paper: '#1E1A16' },
      },
    },
  },
  shape: { borderRadius: 12 },
  typography: {
    // No web fonts: the LAN may not reach the internet.
    fontFamily: 'system-ui, Roboto, "Segoe UI", sans-serif',
    h1: { fontSize: '1.75rem', fontWeight: 700, letterSpacing: '-0.01em' },
    h2: { fontSize: '1.0625rem', fontWeight: 700 },
    button: { textTransform: 'none', fontWeight: 600 },
  },
  components: {
    MuiButton: { defaultProps: { disableElevation: true } },
  },
});
