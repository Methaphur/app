import DeleteIcon from '@mui/icons-material/DeleteOutlined';
import FlagIcon from '@mui/icons-material/FlagOutlined';
import Alert from '@mui/material/Alert';
import IconButton from '@mui/material/IconButton';
import Paper from '@mui/material/Paper';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import { useMutation, useQuery } from '@tanstack/react-query';
import { useState } from 'react';
import { addComment, COMMENT_REPORT_REASONS, deleteComment, getComments, reportComment, type Comment } from '../../api/archive';
import { Field } from '../../components/Fields';
import Form from '../../components/Form';
import LoadError from '../../components/LoadError';
import { useForm } from '../../components/useForm';
import { useAuthStore } from '../../datastore/authStore';
import ReportDialog from './ReportDialog';

export default function Comments({ semester }: { semester: number }) {
  const userId = useAuthStore((state) => state.session?.user.id);
  const [text, setText] = useState('');
  const [reporting, setReporting] = useState<Comment | null>(null);

  // The answer depends on who's asking, since it says which are theirs.
  const { data, error, refetch } = useQuery({
    queryKey: ['archive', 'comments', semester, userId],
    queryFn: () => getComments(semester),
  });
  const form = useForm(
    () => addComment(semester, text),
    () => {
      setText('');
      refetch();
    },
  );
  const remove = useMutation({ mutationFn: deleteComment, onSuccess: () => refetch() });

  return (
    <Stack spacing={1.5} component="section">
      <Typography variant="h2">Comments</Typography>
      {error && !data && <LoadError message={error.message} onRetry={refetch} />}
      {remove.error && <Alert severity="error">{remove.error.message}</Alert>}
      {data?.length === 0 && <Typography color="text.secondary">No comments yet</Typography>}
      {data?.map((comment) => (
        <Paper key={comment.id} variant="outlined" sx={{ p: 2 }}>
          <Stack direction="row" sx={{ justifyContent: 'space-between', alignItems: 'center' }}>
            <Typography variant="body2" color="text.secondary">
              {comment.author}, {new Date(comment.posted).toLocaleDateString('en-IN', { dateStyle: 'medium' })}
            </Typography>
            {comment.mine ? (
              <IconButton size="small" aria-label="Delete comment" disabled={remove.isPending} onClick={() => remove.mutate(comment.id)}>
                <DeleteIcon fontSize="small" />
              </IconButton>
            ) : (
              <IconButton size="small" aria-label="Report comment" onClick={() => setReporting(comment)}>
                <FlagIcon fontSize="small" />
              </IconButton>
            )}
          </Stack>
          <Typography sx={{ whiteSpace: 'pre-wrap', overflowWrap: 'anywhere' }}>{comment.text}</Typography>
        </Paper>
      ))}
      {userId !== undefined && (
        <Form onSubmit={form.submit} busy={form.busy} error={form.error} submitLabel="Comment">
          <Field
            label="Add a comment"
            multiline
            minRows={2}
            value={text}
            onChange={setText}
            error={form.fields.text}
            slotProps={{ htmlInput: { maxLength: 1000 } }}
          />
        </Form>
      )}
      {reporting && (
        <ReportDialog
          title={`Report ${reporting.author}'s comment`}
          reasons={COMMENT_REPORT_REASONS}
          send={(details) => reportComment(reporting.id, details)}
          onClose={() => setReporting(null)}
        />
      )}
    </Stack>
  );
}
