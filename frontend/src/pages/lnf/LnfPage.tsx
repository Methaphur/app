import ItemIcon from '@mui/icons-material/TravelExploreOutlined';
import Avatar from '@mui/material/Avatar';
import Button from '@mui/material/Button';
import List from '@mui/material/List';
import ListItemAvatar from '@mui/material/ListItemAvatar';
import ListItemButton from '@mui/material/ListItemButton';
import ListItemText from '@mui/material/ListItemText';
import Paper from '@mui/material/Paper';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import { Link } from 'react-router-dom';
import { serverUrl } from '../../api/client';
import { formatDay, LOST_CATEGORIES, type LostItem } from '../../api/posts';
import PostFilters, { FilterChip } from '../../components/posts/PostFilters';
import PostResults from '../../components/posts/PostResults';
import { useFilters, usePosts } from '../../components/posts/usePosts';

const KINDS = ['Lost', 'Found'];

export default function LnfPage() {
  const [filters, change] = useFilters(['q', 'kind', 'category', 'mine']);
  const query = usePosts('lnf', filters);

  return (
    <Stack spacing={2.5}>
      <Stack direction="row" sx={{ justifyContent: 'space-between', alignItems: 'start', gap: 2 }}>
        <div>
          <Typography variant="h1">Lost & Found</Typography>
          <Typography color="text.secondary">Lost something, or found it?</Typography>
        </div>
        <Button variant="contained" component={Link} to="/lnf/new">Post</Button>
      </Stack>

      <PostFilters filters={filters} onChange={change} categories={LOST_CATEGORIES}>
        {KINDS.map((kind) => (
          <FilterChip
            key={kind}
            label={kind}
            selected={filters.kind === kind}
            onClick={() => change({ kind: filters.kind === kind ? '' : kind })}
          />
        ))}
      </PostFilters>

      <PostResults query={query} filtered={Object.values(filters).some(Boolean)}>
        {(items) => (
          <Paper variant="outlined">
            <List disablePadding>
              {items.map((item, index) => <Item key={item.id} item={item} divider={index < items.length - 1} />)}
            </List>
          </Paper>
        )}
      </PostResults>
    </Stack>
  );
}

function Item({ item, divider }: { item: LostItem; divider: boolean }) {
  const status = item.hidden ? 'Hidden' : item.claimed ? 'Claimed' : '';
  return (
    <ListItemButton component={Link} to={`/lnf/${item.id}`} divider={divider} sx={{ alignItems: 'start', gap: 2 }}>
      <ListItemAvatar sx={{ mt: 0.5 }}>
        <Avatar
          variant="rounded"
          src={item.photo ? serverUrl(item.photo) : undefined}
          alt=""
          slotProps={{ img: { loading: 'lazy' } }}
          sx={{ width: 72, height: 72, borderRadius: 1 }}
        >
          <ItemIcon />
        </Avatar>
      </ListItemAvatar>
      <ListItemText
        primary={<><strong>{item.kind}:</strong> {item.category}</>}
        secondary={
          <>
            {[status, item.location, formatDay(item.date)].filter(Boolean).join(' · ')}
            <Typography
              component="span"
              variant="body2"
              color="text.primary"
              sx={{ display: '-webkit-box', WebkitBoxOrient: 'vertical', WebkitLineClamp: 2, overflow: 'hidden' }}
            >
              {item.description}
            </Typography>
          </>
        }
        sx={{ minWidth: 0, overflowWrap: 'anywhere' }}
      />
    </ListItemButton>
  );
}
