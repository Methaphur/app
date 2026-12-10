import Alert from '@mui/material/Alert';
import Box from '@mui/material/Box';
import Button from '@mui/material/Button';
import Paper from '@mui/material/Paper';
import Skeleton from '@mui/material/Skeleton';
import Stack from '@mui/material/Stack';
import Tab from '@mui/material/Tab';
import Tabs from '@mui/material/Tabs';
import Typography from '@mui/material/Typography';
import { useQuery } from '@tanstack/react-query';
import { useState } from 'react';
import { DAYS, fetchMenu, isOutdated, MEALS, savedMenu, today, type Day } from '../api/messMenu';

function formatDate(date: Date) {
  return date.toLocaleDateString('en-IN', { weekday: 'short', day: 'numeric', month: 'short' });
}

export default function MessPage() {
  // Until a day is picked, follow the calendar.
  const [picked, setPicked] = useState<Day | null>(null);
  const now = today();
  const day = picked ?? now;

  const { data: menu, isError, isFetching, refetch } = useQuery({
    queryKey: ['mess-menu'],
    queryFn: fetchMenu,
    staleTime: 10 * 60_000,
    // Show the saved menu at once, but treat it as old so that it's refreshed.
    initialData: savedMenu,
    initialDataUpdatedAt: 0,
  });

  const meals = menu?.days[day];

  return (
    <Stack spacing={2.5}>
      <div>
        <Typography variant="h1">Mess menu</Typography>
        {menu?.updated && (
          <Typography variant="body2" color="text.secondary">Updated {formatDate(menu.updated)}</Typography>
        )}
      </div>

      {isError && (
        <Alert
          severity={menu ? 'warning' : 'error'}
          action={<Button color="inherit" size="small" onClick={() => refetch()} disabled={isFetching}>Try again</Button>}
        >
          {menu
            ? "Couldn't refresh, so this is the menu you last saw."
            : "Couldn't load the menu. Check your internet connection."}
        </Alert>
      )}
      {menu && !isError && isOutdated(menu) && (
        <Alert severity="info">This menu is over a week old, so it may have changed.</Alert>
      )}

      <Tabs
        value={day}
        onChange={(_, value: Day) => setPicked(value)}
        variant="fullWidth"
        aria-label="Day of the week"
        sx={{ borderBottom: 1, borderColor: 'divider' }}
      >
        {DAYS.map((name) => (
          <Tab
            key={name}
            value={name}
            id={`tab-${name}`}
            aria-controls="menu"
            aria-label={name === now ? `${name}, today` : name}
            label={name.slice(0, 3)}
            sx={{ minWidth: 0, px: 0.5, fontWeight: name === now ? 800 : 500 }}
          />
        ))}
      </Tabs>

      <Stack role="tabpanel" id="menu" aria-labelledby={`tab-${day}`} spacing={1.5}>
        <Typography variant="h2" component="p">{day === now ? `Today, ${day}` : day}</Typography>

        {!menu && isFetching && MEALS.slice(0, 3).map((meal) => <Skeleton key={meal} variant="rounded" height={120} />)}

        {menu && !meals && (
          <Typography color="text.secondary">The menu for {day} hasn't been posted yet.</Typography>
        )}

        {meals && MEALS.map((meal) => {
          const dishes = meals[meal];
          // The mess doesn't always list snacks, so don't draw attention to it.
          if (meal === 'Snacks' && dishes.length === 0) return null;
          return (
            <Paper key={meal} variant="outlined" sx={{ p: 2 }}>
              <Typography variant="h2" color="primary" gutterBottom>{meal}</Typography>
              {dishes.length > 0 ? (
                <Box component="ul" sx={{ m: 0, p: 0, listStyle: 'none', columnCount: 2, columnGap: 2 }}>
                  {dishes.map((dish, index) => (
                    <Box component="li" key={index} sx={{ py: 0.25, breakInside: 'avoid' }}>{dish}</Box>
                  ))}
                </Box>
              ) : (
                <Typography color="text.secondary">Not posted</Typography>
              )}
            </Paper>
          );
        })}
      </Stack>
    </Stack>
  );
}
