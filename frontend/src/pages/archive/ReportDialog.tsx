import Button from '@mui/material/Button';
import Dialog from '@mui/material/Dialog';
import DialogActions from '@mui/material/DialogActions';
import DialogContent from '@mui/material/DialogContent';
import DialogTitle from '@mui/material/DialogTitle';
import FormControlLabel from '@mui/material/FormControlLabel';
import Radio from '@mui/material/Radio';
import RadioGroup from '@mui/material/RadioGroup';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import { useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import type { ReportDetails } from '../../api/archive';
import { Field } from '../../components/Fields';
import Form from '../../components/Form';
import { useForm } from '../../components/useForm';
import { useAuthStore } from '../../datastore/authStore';

interface Props {
  title: string;
  reasons: Record<string, string>;
  send: (details: ReportDetails) => Promise<unknown>;
  onClose: () => void;
}

export default function ReportDialog({ title, reasons, send, onClose }: Props) {
  const { pathname } = useLocation();
  const loggedIn = useAuthStore((state) => state.session !== null);
  const [reason, setReason] = useState('');
  const [description, setDescription] = useState('');
  const [sent, setSent] = useState(false);
  const form = useForm(() => send({ reason, description }), () => setSent(true));

  let content;
  if (!loggedIn) {
    content = (
      <Stack spacing={2}>
        <Typography>You need to log in to report something.</Typography>
        <Button variant="contained" component={Link} to="/login" state={{ from: pathname }}>Log in</Button>
      </Stack>
    );
  } else if (sent) {
    content = <Typography>Thank you. A moderator will look at it.</Typography>;
  } else {
    content = (
      <Form onSubmit={form.submit} busy={form.busy} error={form.error} submitLabel="Send report">
        <RadioGroup aria-label="What's wrong with it?" value={reason} onChange={(_, value) => setReason(value)}>
          {Object.entries(reasons).map(([value, label]) => (
            <FormControlLabel key={value} value={value} label={label} required={false} control={<Radio inputProps={{ required: true }} />} />
          ))}
        </RadioGroup>
        <Field
          label="Anything to add?"
          required={false}
          multiline
          minRows={2}
          value={description}
          onChange={setDescription}
          error={form.fields.description}
          slotProps={{ htmlInput: { maxLength: 1000 } }}
        />
      </Form>
    );
  }

  return (
    <Dialog open onClose={onClose} fullWidth maxWidth="xs">
      <DialogTitle sx={{ overflowWrap: 'anywhere' }}>{title}</DialogTitle>
      <DialogContent>{content}</DialogContent>
      <DialogActions>
        <Button onClick={onClose}>{sent ? 'Close' : 'Cancel'}</Button>
      </DialogActions>
    </Dialog>
  );
}
