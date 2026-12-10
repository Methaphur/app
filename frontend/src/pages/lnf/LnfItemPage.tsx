import Skeleton from '@mui/material/Skeleton';
import Stack from '@mui/material/Stack';
import { formatDay } from '../../api/posts';
import BackLink from '../../components/BackLink';
import LoadError from '../../components/LoadError';
import PostView from '../../components/posts/PostView';
import { usePost } from '../../components/posts/usePosts';

export default function LnfItemPage() {
  const { post: item, error, refetch } = usePost('lnf');
  return (
    <Stack spacing={2.5}>
      <BackLink to="/lnf">Lost & Found</BackLink>
      {error && <LoadError message={error} onRetry={refetch} />}
      {!item && !error && <Skeleton variant="rounded" height={320} />}
      {item && (
        <PostView
          section="lnf"
          post={item}
          title={`${item.kind}: ${item.category}`}
          subject={`${item.kind}: ${item.category}, ${item.location}`}
          facts={{ Where: item.location, When: formatDay(item.date), Posted: formatDay(item.created) }}
          contactTitle={item.kind === 'Lost' ? 'Found it?' : 'Is it yours?'}
          finished={item.claimed}
          finishedField="claimed"
        />
      )}
    </Stack>
  );
}
