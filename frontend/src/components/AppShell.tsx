import ArchiveIcon from '@mui/icons-material/MenuBookOutlined';
import CareersIcon from '@mui/icons-material/SchoolOutlined';
import EventsIcon from '@mui/icons-material/EventOutlined';
import ListingsIcon from '@mui/icons-material/SellOutlined';
import LnfIcon from '@mui/icons-material/TravelExploreOutlined';
import MessIcon from '@mui/icons-material/RestaurantOutlined';
import MoreIcon from '@mui/icons-material/PersonOutlined';
import Badge from '@mui/material/Badge';
import BottomNavigation from '@mui/material/BottomNavigation';
import BottomNavigationAction from '@mui/material/BottomNavigationAction';
import Box from '@mui/material/Box';
import Container from '@mui/material/Container';
import List from '@mui/material/List';
import ListItemButton from '@mui/material/ListItemButton';
import ListItemIcon from '@mui/material/ListItemIcon';
import ListItemText from '@mui/material/ListItemText';
import Paper from '@mui/material/Paper';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import useMediaQuery from '@mui/material/useMediaQuery';
import { useEffect, type ReactNode } from 'react';
import { Link, Outlet, useLocation, useNavigationType } from 'react-router-dom';
import { HAS_ALERTS } from '../native/alerts';
import AppUpdates from './AppUpdates';
import { useUnread } from './useUnread';

const SECTIONS = [
  { path: '/mess', label: 'Mess', icon: <MessIcon /> },
  { path: '/archive', label: 'Archive', icon: <ArchiveIcon /> },
  { path: '/events', label: 'Events', icon: <EventsIcon /> },
  // The full name doesn't fit on the smallest phones.
  { path: '/lnf', label: 'Lost & Found', short: 'Lost', icon: <LnfIcon /> },
  { path: '/listings', label: 'Listings', icon: <ListingsIcon /> },
  { path: '/careers', label: 'Careers', icon: <CareersIcon /> },
  { path: '/more', label: 'You', icon: <MoreIcon /> },
];

const RAIL_WIDTH = 232;

/** Navigation along the bottom on phones, and down the side on bigger screens. */
export default function AppShell() {
  const { pathname } = useLocation();
  const navigationType = useNavigationType();

  // Start new pages at the top. Going back, the browser returns to where you were.
  useEffect(() => {
    if (navigationType !== 'POP') window.scrollTo(0, 0);
  }, [pathname, navigationType]);

  const narrow = useMediaQuery('(max-width: 374px)');
  const unread = useUnread();
  // Notifications are reached from "You".
  const place = pathname.startsWith('/notifications') ? '/more' : pathname;
  const current = SECTIONS.find(({ path }) => place === path || place.startsWith(`${path}/`))?.path ?? null;
  const withBadge = (path: string, icon: ReactNode) =>
    path === '/more' ? <Badge badgeContent={unread} max={9} color="error">{icon}</Badge> : icon;

  return (
    <Box sx={{ minHeight: '100dvh', pl: { md: `${RAIL_WIDTH}px` } }}>
      <Box
        component="nav"
        aria-label="Sections"
        sx={{
          display: { xs: 'none', md: 'block' },
          position: 'fixed',
          inset: '0 auto 0 0',
          width: RAIL_WIDTH,
          p: 2,
          borderRight: 1,
          borderColor: 'divider',
          bgcolor: 'background.paper',
        }}
      >
        <Stack direction="row" spacing={1.5} sx={{ alignItems: 'center', px: 2, py: 1.5 }}>
          <img src="/logo.svg" alt="" width={36} height={36} />
          <Typography component="div" sx={{ fontWeight: 800, fontSize: '1.125rem', color: 'primary.main' }}>
            NISER App
          </Typography>
        </Stack>
        <List>
          {SECTIONS.map(({ path, label, icon }) => (
            <ListItemButton
              key={path}
              component={Link}
              to={path}
              selected={path === current}
              aria-current={path === current ? 'page' : undefined}
              sx={{ borderRadius: 2, mb: 0.5 }}
            >
              <ListItemIcon sx={{ minWidth: 40, color: path === current ? 'primary.main' : undefined }}>{withBadge(path, icon)}</ListItemIcon>
              <ListItemText primary={label} />
            </ListItemButton>
          ))}
        </List>
      </Box>

      <Container
        component="main"
        maxWidth="sm"
        sx={{
          pt: 'calc(var(--safe-top) + 24px)',
          pb: { xs: 'calc(var(--safe-bottom) + 88px)', md: 4 },
        }}
      >
        {HAS_ALERTS && <AppUpdates />}
        <Outlet />
      </Container>

      <Paper
        component="nav"
        aria-label="Sections"
        square
        elevation={0}
        sx={{
          display: { md: 'none' },
          position: 'fixed',
          inset: 'auto 0 0 0',
          zIndex: 'appBar',
          borderTop: 1,
          borderColor: 'divider',
          pb: 'var(--safe-bottom)',
        }}
      >
        <BottomNavigation value={current} showLabels sx={{ height: 64, bgcolor: 'transparent' }}>
          {SECTIONS.map(({ path, label, short, icon }) => (
            <BottomNavigationAction
              key={path}
              component={Link}
              to={path}
              value={path}
              label={narrow ? short ?? label : label}
              icon={withBadge(path, icon)}
              aria-current={path === current ? 'page' : undefined}
              sx={{
                minWidth: 0,
                px: 0.5,
                // Stop long labels growing and wrapping when selected.
                '& .MuiBottomNavigationAction-label, & .MuiBottomNavigationAction-label.Mui-selected': {
                  fontSize: '0.6875rem',
                  whiteSpace: 'nowrap',
                },
              }}
            />
          ))}
        </BottomNavigation>
      </Paper>
    </Box>
  );
}
