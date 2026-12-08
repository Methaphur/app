import GoIcon from '@mui/icons-material/ChevronRight';
import OpenIcon from '@mui/icons-material/OpenInNew';
import Button from '@mui/material/Button';
import List from '@mui/material/List';
import ListItemButton from '@mui/material/ListItemButton';
import ListItemText from '@mui/material/ListItemText';
import Paper from '@mui/material/Paper';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import { Link } from 'react-router-dom';
import { logout } from '../api/auth';
import { useUnread } from '../components/useUnread';
import { useAuthStore } from '../datastore/authStore';

const LINKS = [
  { label: 'Canteen menu', url: 'https://www.niser.ac.in/hostels/canteenmenu/' },
  { label: 'Event management', url: 'https://sdgniser.github.io/event-management/' },
];

export default function MorePage() {
  const user = useAuthStore((state) => state.session?.user);
  const unread = useUnread();

  return (
    <Stack spacing={4}>
      {user ? (
        <Stack spacing={2}>
          <div>
            <Typography variant="h1" sx={{ overflowWrap: 'anywhere' }}>{user.name}</Typography>
            <Typography color="text.secondary" sx={{ overflowWrap: 'anywhere' }}>{user.email}</Typography>
          </div>
          <Paper variant="outlined">
            <List disablePadding>
              <ListItemButton component={Link} to="/notifications" divider>
                <ListItemText primary="Notifications" secondary={unread > 0 ? `${unread} new` : undefined} />
                <GoIcon color="action" />
              </ListItemButton>
              <ListItemButton component={Link} to="/notifications/settings">
                <ListItemText primary="Notification settings" />
                <GoIcon color="action" />
              </ListItemButton>
            </List>
          </Paper>
          <Button variant="outlined" onClick={logout} sx={{ alignSelf: 'start' }}>Log out</Button>
        </Stack>
      ) : (
        <Stack spacing={2}>
          <div>
            <Typography variant="h1">You're not logged in</Typography>
            <Typography color="text.secondary">You can look around without an account, but you need one to post.</Typography>
          </div>
          <Stack direction="row" spacing={1.5}>
            <Button variant="contained" component={Link} to="/login">Log in</Button>
            <Button variant="outlined" component={Link} to="/signup">Create an account</Button>
          </Stack>
        </Stack>
      )}

      <Stack spacing={1}>
        <Typography variant="h2">Also useful</Typography>
        <Paper variant="outlined">
          <List disablePadding>
            {LINKS.map(({ label, url }) => (
              <ListItemButton key={url} component="a" href={url} target="_blank" rel="noreferrer">
                <ListItemText primary={label} />
                <OpenIcon fontSize="small" color="action" />
              </ListItemButton>
            ))}
          </List>
        </Paper>
      </Stack>
    </Stack>
  );
}
