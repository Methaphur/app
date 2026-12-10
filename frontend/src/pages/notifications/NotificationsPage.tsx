import SettingsIcon from '@mui/icons-material/SettingsOutlined';
import Alert from '@mui/material/Alert';
import Box from '@mui/material/Box';
import Button from '@mui/material/Button';
import List from '@mui/material/List';
import ListItemButton from '@mui/material/ListItemButton';
import ListItemText from '@mui/material/ListItemText';
import Paper from '@mui/material/Paper';
import Skeleton from '@mui/material/Skeleton';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import { useInfiniteQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import { getNotifications, markRead, type Notification } from '../../api/notifications';
import { formatTime } from '../../api/posts';
import BackLink from '../../components/BackLink';
import LoadError from '../../components/LoadError';
import { useUnread } from '../../components/useUnread';
import { useAlertStore } from '../../datastore/alertStore';
import { useAuthStore } from '../../datastore/authStore';
import { HAS_ALERTS } from '../../native/alerts';

export default function NotificationsPage() {
  const userId = useAuthStore((state) => state.session?.user.id);
  const queryClient = useQueryClient();
  const unread = useUnread();
  const alertsOn = useAlertStore((state) => state.on);
  const { data, error, refetch, hasNextPage, fetchNextPage, isFetchingNextPage } = useInfiniteQuery({
    queryKey: ['notifications', 'list', userId],
    queryFn: ({ pageParam }) => getNotifications(pageParam),
    initialPageParam: 1,
    getNextPageParam: (last, pages) => (last.next ? pages.length + 1 : undefined),
    // Always look for new ones.
    staleTime: 0,
  });
  const read = useMutation({
    mutationFn: markRead,
    onSettled: () => queryClient.invalidateQueries({ queryKey: ['notifications'] }),
  });

  // One that arrives meanwhile pushes others onto the next page, so some come twice.
  const all = data?.pages.flatMap((page) => page.results);
  const notifications = all && [...new Map(all.map((each) => [each.id, each])).values()];

  return (
    <Stack spacing={2.5}>
      <BackLink to="/more">You</BackLink>
      <Typography variant="h1">Notifications</Typography>
      <Stack direction="row" useFlexGap sx={{ gap: 1, flexWrap: 'wrap' }}>
        <Button variant="outlined" component={Link} to="/notifications/settings" startIcon={<SettingsIcon />}>Choose what you get</Button>
        {unread > 0 && <Button disabled={read.isPending} onClick={() => read.mutate(undefined)}>Mark all as read</Button>}
      </Stack>
      {HAS_ALERTS && !alertsOn && (
        <Alert severity="info" action={<Button color="inherit" size="small" component={Link} to="/notifications/settings">Turn on</Button>}>
          This phone doesn't show alerts yet.
        </Alert>
      )}
      {read.error && <Alert severity="error">{read.error.message}</Alert>}
      {error && <LoadError message={error.message} onRetry={refetch} />}
      {!notifications && !error && <Skeleton variant="rounded" height={320} />}
      {notifications?.length === 0 && <Typography color="text.secondary">Nothing yet.</Typography>}
      {notifications && notifications.length > 0 && (
        <Paper variant="outlined">
          <List disablePadding>
            {notifications.map((each, index) => (
              <Item
                key={each.id}
                notification={each}
                divider={index < notifications.length - 1}
                onOpen={() => !each.read && read.mutate([each.id])}
              />
            ))}
          </List>
        </Paper>
      )}
      {hasNextPage && (
        <Button variant="outlined" disabled={isFetchingNextPage} onClick={() => fetchNextPage()} sx={{ alignSelf: 'center' }}>
          {isFetchingNextPage ? 'Loading…' : 'Show more'}
        </Button>
      )}
    </Stack>
  );
}

interface ItemProps {
  notification: Notification;
  divider: boolean;
  onOpen: () => void;
}

function Item({ notification: { title, body, path, created, read }, divider, onOpen }: ItemProps) {
  return (
    <ListItemButton component={Link} to={path} onClick={onOpen} divider={divider} sx={{ alignItems: 'start', gap: 1.5 }}>
      <Box
        role="img"
        aria-label={read ? 'Read' : 'Not read'}
        sx={{ width: 10, height: 10, mt: 1.25, borderRadius: '50%', flexShrink: 0, bgcolor: read ? 'transparent' : 'primary.main' }}
      />
      <ListItemText
        primary={title}
        secondary={<>{body}<br />{formatTime(created)}</>}
        slotProps={{ primary: { sx: { fontWeight: read ? 400 : 700 } } }}
        sx={{ minWidth: 0, overflowWrap: 'anywhere' }}
      />
    </ListItemButton>
  );
}
