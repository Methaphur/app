import Alert from '@mui/material/Alert';
import Button from '@mui/material/Button';
import Dialog from '@mui/material/Dialog';
import DialogActions from '@mui/material/DialogActions';
import DialogContent from '@mui/material/DialogContent';
import DialogTitle from '@mui/material/DialogTitle';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import { useMutation } from '@tanstack/react-query';
import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { changePost, deletePost, type Section } from '../../api/posts';
import { useRefreshPosts } from './usePosts';

interface Props {
  section: Section;
  id: number;
  finished: boolean;
  finishedField: 'claimed' | 'sold';
}

export default function OwnerActions({ section, id, finished, finishedField }: Props) {
  const navigate = useNavigate();
  const refresh = useRefreshPosts(section);
  const [confirming, setConfirming] = useState(false);

  const finish = useMutation({
    mutationFn: () => changePost(section, id, { [finishedField]: !finished }),
    onSuccess: refresh,
  });
  const remove = useMutation({
    mutationFn: () => deletePost(section, id),
    onSuccess: () => {
      navigate(`/${section}`, { replace: true });
      refresh();
    },
  });

  return (
    <Stack spacing={1.5}>
      {finish.error && <Alert severity="error">{finish.error.message}</Alert>}
      <Stack direction="row" useFlexGap sx={{ gap: 1, flexWrap: 'wrap' }}>
        <Button variant={finished ? 'outlined' : 'contained'} disabled={finish.isPending} onClick={() => finish.mutate()}>
          {finished ? `Not ${finishedField} after all` : `Mark as ${finishedField}`}
        </Button>
        <Button variant="outlined" component={Link} to={`/${section}/${id}/edit`}>Edit</Button>
        <Button variant="outlined" color="error" onClick={() => setConfirming(true)}>Delete</Button>
      </Stack>
      <Dialog open={confirming} onClose={() => setConfirming(false)}>
        <DialogTitle>Delete this post?</DialogTitle>
        <DialogContent>
          {remove.error && <Alert severity="error" sx={{ mb: 2 }}>{remove.error.message}</Alert>}
          <Typography>You can't get it back.</Typography>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setConfirming(false)}>Cancel</Button>
          <Button color="error" disabled={remove.isPending} onClick={() => remove.mutate()}>Delete</Button>
        </DialogActions>
      </Dialog>
    </Stack>
  );
}
