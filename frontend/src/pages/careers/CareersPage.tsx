import SavedIcon from '@mui/icons-material/Bookmark';
import Button from '@mui/material/Button';
import List from '@mui/material/List';
import ListItemButton from '@mui/material/ListItemButton';
import ListItemText from '@mui/material/ListItemText';
import Paper from '@mui/material/Paper';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import { Link } from 'react-router-dom';
import { dateLabel, daysUntil, formatDeadline, OPPORTUNITY_CATEGORIES, type Opportunity } from '../../api/posts';
import PostFilters, { FilterChip } from '../../components/posts/PostFilters';
import PostResults from '../../components/posts/PostResults';
import { useFilters, usePosts } from '../../components/posts/usePosts';
import { useAuthStore } from '../../datastore/authStore';

const SOON_DAYS = 7;

export default function CareersPage() {
  const [filters, change] = useFilters(['q', 'category', 'mine', 'saved']);
  const query = usePosts('careers', filters);
  const loggedIn = useAuthStore((state) => state.session !== null);

  return (
    <Stack spacing={2.5}>
      <Stack direction="row" sx={{ justifyContent: 'space-between', alignItems: 'start', gap: 2 }}>
        <div>
          <Typography variant="h1">Careers</Typography>
          <Typography color="text.secondary">Internships, PhDs, conferences and more</Typography>
        </div>
        <Button variant="contained" component={Link} to="/careers/new">Post</Button>
      </Stack>

      <PostFilters filters={filters} onChange={change} categories={OPPORTUNITY_CATEGORIES}>
        {loggedIn && (
          <FilterChip label="Saved" selected={Boolean(filters.saved)} onClick={() => change({ saved: filters.saved ? '' : '1' })} />
        )}
      </PostFilters>

      <PostResults query={query} filtered={Object.values(filters).some(Boolean)}>
        {(opportunities) => (
          <Paper variant="outlined">
            <List disablePadding>
              {opportunities.map((each, index) => (
                <Item key={each.id} opportunity={each} divider={index < opportunities.length - 1} />
              ))}
            </List>
          </Paper>
        )}
      </PostResults>
    </Stack>
  );
}

function Item({ opportunity, divider }: { opportunity: Opportunity; divider: boolean }) {
  const { id, title, category, organisation, deadline, hidden, closed, saved } = opportunity;
  const status = hidden ? 'Hidden' : closed ? 'Closed' : '';
  const days = deadline && !closed ? daysUntil(deadline) : null;
  const soon = days !== null && days >= 0 && days <= SOON_DAYS;
  return (
    <ListItemButton component={Link} to={`/careers/${id}`} divider={divider} sx={{ alignItems: 'start', gap: 1 }}>
      <ListItemText
        primary={title}
        secondary={
          <>
            {[status, category, organisation].filter(Boolean).join(' · ')}
            {deadline && (
              <Typography
                component="span"
                variant="body2"
                color={soon ? 'primary' : 'text.primary'}
                sx={{ display: 'block', fontWeight: soon ? 700 : 400 }}
              >
                {dateLabel(category)}: {formatDeadline(deadline)}
              </Typography>
            )}
          </>
        }
        slotProps={{ primary: { sx: { fontWeight: 600 } } }}
        sx={{ minWidth: 0, overflowWrap: 'anywhere' }}
      />
      {saved && <SavedIcon fontSize="small" color="primary" titleAccess="Saved" sx={{ mt: 1 }} />}
    </ListItemButton>
  );
}
