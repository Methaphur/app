import AddIcon from '@mui/icons-material/Add';
import TrophyIcon from '@mui/icons-material/EmojiEventsOutlined';
import SearchIcon from '@mui/icons-material/Search';
import Button from '@mui/material/Button';
import Chip from '@mui/material/Chip';
import InputAdornment from '@mui/material/InputAdornment';
import MuiLink from '@mui/material/Link';
import List from '@mui/material/List';
import ListItemButton from '@mui/material/ListItemButton';
import ListItemText from '@mui/material/ListItemText';
import Paper from '@mui/material/Paper';
import Skeleton from '@mui/material/Skeleton';
import Stack from '@mui/material/Stack';
import TextField from '@mui/material/TextField';
import Typography from '@mui/material/Typography';
import { useQuery } from '@tanstack/react-query';
import { useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { getCourses, getPopular, matchedInstructors, searchCourses } from '../../api/archive';
import LoadError from '../../components/LoadError';
import { useMe } from '../../components/useMe';
import { useAuthStore } from '../../datastore/authStore';

export default function ArchivePage() {
  // Also kept in the address, so that coming back from a course keeps the search.
  // Not only there: the router updates it too slowly for typing.
  const [params, setParams] = useSearchParams();
  const [search, setSearch] = useState(params.get('q') ?? '');
  const [school, setSchool] = useState(params.get('school') ?? '');

  const filter = (newSearch: string, newSchool: string) => {
    setSearch(newSearch);
    setSchool(newSchool);
    const filters = { q: newSearch, school: newSchool };
    setParams(Object.entries(filters).filter(([, value]) => value), { replace: true });
  };

  const { data, error, refetch } = useQuery({ queryKey: ['archive', 'courses'], queryFn: getCourses });
  const userId = useAuthStore((state) => state.session?.user.id);
  const { data: popular } = useQuery({ queryKey: ['archive', 'popular', userId], queryFn: getPopular });
  const { data: me } = useMe();
  const found = data && searchCourses(data.courses, search, school);
  const schools = data?.schools.filter(({ abbr }) => data.courses.some((course) => course.school === abbr));

  return (
    <Stack spacing={2.5}>
      <div>
        <Stack direction="row" useFlexGap sx={{ columnGap: 2, rowGap: 0.5, flexWrap: 'wrap', alignItems: 'center' }}>
          <Typography variant="h1" sx={{ mr: 'auto' }}>Archive</Typography>
          {/* At the top, so nobody has to scroll past every course to add one. */}
          <Stack direction="row" spacing={0.5}>
            <Button size="small" component={Link} to="/archive/suggest" startIcon={<AddIcon />} sx={{ whiteSpace: 'nowrap' }}>
              Add a course
            </Button>
            <Button
              size="small"
              component={Link}
              to="/archive/leaderboard"
              startIcon={<TrophyIcon />}
              sx={{ whiteSpace: 'nowrap' }}
            >
              Top uploaders
            </Button>
          </Stack>
        </Stack>
        <Typography color="text.secondary">Question papers, notes and books for every course</Typography>
      </div>

      <TextField
        fullWidth
        type="search"
        placeholder="Code, name or instructor"
        value={search}
        onChange={(event) => filter(event.target.value, school)}
        slotProps={{
          htmlInput: { 'aria-label': 'Search courses' },
          input: {
            startAdornment: <InputAdornment position="start"><SearchIcon /></InputAdornment>,
          },
        }}
      />

      {schools && schools.length > 1 && (
        <Stack direction="row" useFlexGap sx={{ gap: 1, flexWrap: 'wrap' }} role="group" aria-label="School">
          {schools.map(({ abbr, name }) => (
            <Chip
              key={abbr}
              label={abbr}
              title={name}
              color={abbr === school ? 'primary' : 'default'}
              variant={abbr === school ? 'filled' : 'outlined'}
              aria-pressed={abbr === school}
              onClick={() => filter(search, abbr === school ? '' : abbr)}
            />
          ))}
        </Stack>
      )}

      {!search && !school && popular && popular.courses.length > 0 && (
        <Stack spacing={1}>
          <Typography variant="h2" component="h2">{popular.label}</Typography>
          <Stack direction="row" useFlexGap sx={{ gap: 1, flexWrap: 'wrap' }}>
            {popular.courses.map(({ code, name }) => (
              <Chip
                key={code}
                component={Link}
                to={`/archive/${encodeURIComponent(code)}`}
                clickable
                variant="outlined"
                label={<><strong>{code}</strong> {name}</>}
                sx={{ maxWidth: '100%' }}
              />
            ))}
          </Stack>
          {me && (me.batch === null || !me.school) && (
            <Typography variant="body2" color="text.secondary">
              <MuiLink component={Link} to="/more">Add your batch and school</MuiLink> to see what your batch is opening.
            </Typography>
          )}
        </Stack>
      )}

      {error && !data && <LoadError message={error.message} onRetry={refetch} />}
      {!data && !error && <Skeleton variant="rounded" height={320} />}

      {found && found.length > 0 && (
        <Paper variant="outlined">
          <List disablePadding>
            {found.map((course, index) => {
              const { code, formerly, name, files } = course;
              const taughtBy = matchedInstructors(course, search);
              return (
                <ListItemButton
                  key={code}
                  component={Link}
                  to={`/archive/${encodeURIComponent(code)}`}
                  divider={index < found.length - 1}
                >
                  <ListItemText
                    primary={<><strong>{code}</strong> {name}</>}
                    secondary={[
                      files === 0 ? 'No files yet' : files === 1 ? '1 file' : `${files} files`,
                      formerly && `Formerly ${formerly}`,
                      taughtBy.length > 0 && `Taught by ${taughtBy.join(', ')}`,
                    ].filter(Boolean).join(' · ')}
                  />
                </ListItemButton>
              );
            })}
          </List>
        </Paper>
      )}

      {found && found.length === 0 && (
        <Stack spacing={1} sx={{ alignItems: 'start' }}>
          <Typography color="text.secondary">No courses match that.</Typography>
          <Button variant="outlined" component={Link} to="/archive/suggest" startIcon={<AddIcon />}>Add a course</Button>
        </Stack>
      )}
    </Stack>
  );
}
