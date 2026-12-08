import Alert from '@mui/material/Alert';
import Button from '@mui/material/Button';
import Skeleton from '@mui/material/Skeleton';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import type { ReactNode } from 'react';
import type { Post } from '../../api/posts';
import LoadError from '../LoadError';
import type { PostQuery } from './usePosts';

interface Props<T extends Post> {
  query: PostQuery<T>;
  /** Whether the list is narrowed down. */
  filtered: boolean;
  children: (posts: T[]) => ReactNode;
}

/** A list of posts, and whatever else there is to say about it. */
export default function PostResults<T extends Post>({ query, filtered, children }: Props<T>) {
  const { posts, error, refetch, hasNextPage, fetchNextPage, isFetchingNextPage } = query;
  if (!posts) {
    return error ? <LoadError message={error.message} onRetry={refetch} /> : <Skeleton variant="rounded" height={320} />;
  }
  return (
    <Stack spacing={2}>
      {posts.length > 0
        ? children(posts)
        : <Typography color="text.secondary">{filtered ? 'Nothing matches that.' : 'Nothing here yet.'}</Typography>}
      {error && <Alert severity="error">{error.message}</Alert>}
      {hasNextPage && (
        <Button variant="outlined" disabled={isFetchingNextPage} onClick={() => fetchNextPage()} sx={{ alignSelf: 'center' }}>
          {isFetchingNextPage ? 'Loading…' : 'Show more'}
        </Button>
      )}
    </Stack>
  );
}
