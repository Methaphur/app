import OnIcon from '@mui/icons-material/Bookmark';
import OffIcon from '@mui/icons-material/BookmarkBorderOutlined';
import Button from '@mui/material/Button';
import FormHelperText from '@mui/material/FormHelperText';
import { useMutation } from '@tanstack/react-query';
import { Link, useLocation } from 'react-router-dom';
import { daysUntil, saveOpportunity, type Opportunity } from '../../api/posts';
import { useRefreshPosts } from '../../components/posts/usePosts';
import { useAuthStore } from '../../datastore/authStore';

/** Saves an opportunity, to be reminded of it. */
export default function SaveButton({ opportunity: { id, saved, deadline } }: { opportunity: Opportunity }) {
  const loggedIn = useAuthStore((state) => state.session !== null);
  const { pathname } = useLocation();
  const refresh = useRefreshPosts('careers');
  const save = useMutation({ mutationFn: (on: boolean) => saveOpportunity(id, on), onSuccess: refresh });

  const label = deadline && daysUntil(deadline) >= 0 ? 'Save and remind me' : 'Save';
  if (!loggedIn) {
    return (
      <Button variant="outlined" startIcon={<OffIcon />} component={Link} to="/login" state={{ from: pathname }}>
        Log in to save
      </Button>
    );
  }
  return (
    <>
      <Button
        variant="outlined"
        aria-pressed={saved}
        disabled={save.isPending}
        startIcon={saved ? <OnIcon /> : <OffIcon />}
        onClick={() => save.mutate(!saved)}
      >
        {saved ? 'Saved' : label}
      </Button>
      {(save.error || saved) && (
        <FormHelperText error={Boolean(save.error)} sx={{ flexBasis: '100%' }}>
          {save.error?.message ?? "You'll be reminded a week before any deadline and again the day before, and told if it changes."}
        </FormHelperText>
      )}
    </>
  );
}
