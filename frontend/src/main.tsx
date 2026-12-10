import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import CssBaseline from '@mui/material/CssBaseline';
import { ThemeProvider } from '@mui/material/styles';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { BrowserRouter } from 'react-router-dom';
import App from './App';
import { ThemeColor } from './components/ThemeChoice';
import './index.css';
import { theme } from './theme';

const queryClient = new QueryClient({
  defaultOptions: {
    // Being on the LAN and being on the internet are different things here, so
    // always try rather than trust the browser's idea of "online".
    queries: { networkMode: 'always', retry: 1, staleTime: 60_000 },
    mutations: { networkMode: 'always' },
  },
});

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <ThemeProvider theme={theme}>
      <CssBaseline enableColorScheme />
      <ThemeColor />
      <QueryClientProvider client={queryClient}>
        <BrowserRouter>
          <App />
        </BrowserRouter>
      </QueryClientProvider>
    </ThemeProvider>
  </StrictMode>,
);
