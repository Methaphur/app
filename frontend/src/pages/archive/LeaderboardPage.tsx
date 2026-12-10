import List from '@mui/material/List';
import ListItem from '@mui/material/ListItem';
import ListItemText from '@mui/material/ListItemText';
import MenuItem from '@mui/material/MenuItem';
import Paper from '@mui/material/Paper';
import Skeleton from '@mui/material/Skeleton';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import { keepPreviousData, useQuery } from '@tanstack/react-query';
import { useSearchParams } from 'react-router-dom';
import { getLeaderboard, type LeaderboardRound } from '../../api/archive';
import BackLink from '../../components/BackLink';
import { Field } from '../../components/Fields';
import LoadError from '../../components/LoadError';

const formatDay = (moment: string) =>
  new Date(moment).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' });

const when = ({ start, end }: LeaderboardRound) =>
  end ? `${formatDay(start)} to ${formatDay(end)}` : `Since ${formatDay(start)}`;

const files = (count: number) => (count === 1 ? '1 file' : `${count} files`);

export default function LeaderboardPage() {
  // In the address, so that back and forth keeps the round.
  const [params, setParams] = useSearchParams();
  const chosen = params.get('round') ?? '';
  const { data, error, refetch } = useQuery({
    queryKey: ['archive', 'leaderboard', chosen],
    queryFn: () => getLeaderboard(chosen),
    placeholderData: keepPreviousData,
  });
  const round = data?.rounds.find(({ id }) => id === data.round);
  const current = round && round.end === null;

  return (
    <Stack spacing={2.5}>
      <BackLink to="/archive">Archive</BackLink>
      <div>
        <Typography variant="h1">Top uploaders</Typography>
        <Typography color="text.secondary">
          {round ? `${round.name} · ${when(round)}` : 'Who has added the most to the archive'}
        </Typography>
      </div>

      {error && !data && <LoadError message={error.message} onRetry={refetch} />}
      {!data && !error && <Skeleton variant="rounded" height={320} />}

      {data && data.rounds.length > 1 && (
        <Field
          select
          label="Round"
          required={false}
          value={String(data.round)}
          onChange={(value) => setParams(value === String(data.rounds[0].id) ? {} : { round: value }, { replace: true })}
        >
          {data.rounds.map((each) => (
            <MenuItem key={each.id} value={String(each.id)}>
              {each.name}{each.end === null && ' (now)'}
            </MenuItem>
          ))}
        </Field>
      )}

      {data && !round && <Typography>The leaderboard hasn't started yet.</Typography>}

      {data && round && data.you && (
        <Typography sx={{ fontWeight: 500 }}>
          {data.you.rank
            ? `You're #${data.you.rank}, with ${files(data.you.uploads)}.`
            : current ? "You haven't added anything this round yet." : "You didn't add anything that round."}
        </Typography>
      )}

      {data && round && data.leaders.length === 0 && (
        <Typography color="text.secondary">
          {current ? 'Nobody has added anything this round yet. Open a course and add a file to be first.'
            : 'Nobody added anything that round.'}
        </Typography>
      )}

      {data && data.leaders.length > 0 && (
        <Paper variant="outlined">
          <List disablePadding aria-label="Top uploaders">
            {data.leaders.map(({ rank, name, uploads }, index) => (
              <ListItem key={`${rank} ${name} ${index}`} divider={index < data.leaders.length - 1}>
                <Typography
                  aria-label={`Rank ${rank}`}
                  sx={{ width: '2.5em', flexShrink: 0, fontWeight: 700, color: rank <= 3 ? 'primary.main' : 'text.secondary' }}
                >
                  {rank}
                </Typography>
                <ListItemText primary={name} sx={{ overflowWrap: 'anywhere' }} />
                <Typography color="text.secondary" sx={{ flexShrink: 0, pl: 2 }}>{files(uploads)}</Typography>
              </ListItem>
            ))}
          </List>
        </Paper>
      )}

      {round && (
        <Typography variant="body2" color="text.secondary">
          Each file counts once it's in the archive. Files added anonymously don't count.
          {current && ' A new round starts everyone at zero again; every file stays.'}
        </Typography>
      )}
    </Stack>
  );
}
