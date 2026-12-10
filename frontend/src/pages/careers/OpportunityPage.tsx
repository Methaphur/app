import OpenIcon from '@mui/icons-material/OpenInNew';
import Alert from '@mui/material/Alert';
import Button from '@mui/material/Button';
import Skeleton from '@mui/material/Skeleton';
import Stack from '@mui/material/Stack';
import { dateLabel, daysUntil, formatDay, formatDeadline } from '../../api/posts';
import BackLink from '../../components/BackLink';
import LoadError from '../../components/LoadError';
import PostView from '../../components/posts/PostView';
import { usePost } from '../../components/posts/usePosts';
import SaveButton from './SaveButton';

export default function OpportunityPage() {
  const { post, error, refetch } = usePost('careers');
  const over = post !== undefined && post.deadline !== null && daysUntil(post.deadline) < 0;
  return (
    <Stack spacing={2.5}>
      <BackLink to="/careers">Careers</BackLink>
      {error && <LoadError message={error} onRetry={refetch} />}
      {!post && !error && <Skeleton variant="rounded" height={320} />}
      {post && over && !post.closed && <Alert severity="info">The {dateLabel(post.category).toLowerCase()} has passed.</Alert>}
      {post && (
        <PostView
          section="careers"
          post={post}
          title={post.title}
          subject={post.title}
          facts={{
            Category: post.category,
            Where: post.organisation,
            ...(post.deadline && { [dateLabel(post.category)]: formatDeadline(post.deadline) }),
            Posted: formatDay(post.created),
          }}
          contactTitle="Posted by"
          finished={post.closed}
          finishedField="closed"
          more={
            <Stack direction="row" useFlexGap sx={{ gap: 1, flexWrap: 'wrap' }}>
              {post.link && (
                <Button variant="contained" component="a" href={post.link} target="_blank" rel="noreferrer" endIcon={<OpenIcon />}>
                  Open the website
                </Button>
              )}
              <SaveButton opportunity={post} />
            </Stack>
          }
        />
      )}
    </Stack>
  );
}
