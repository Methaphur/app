import UploadIcon from '@mui/icons-material/UploadFileOutlined';
import Alert from '@mui/material/Alert';
import Button from '@mui/material/Button';
import Checkbox from '@mui/material/Checkbox';
import FormControlLabel from '@mui/material/FormControlLabel';
import FormHelperText from '@mui/material/FormHelperText';
import Paper from '@mui/material/Paper';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import { useRef, useState } from 'react';
import { formatSize, UPLOAD_TYPES, uploadFile } from '../../api/archive';
import { ApiError } from '../../api/client';
import { Field } from '../../components/Fields';
import Form from '../../components/Form';
import { useForm } from '../../components/useForm';
import { useBackHandler } from '../../navigation/back';

const NAMES = ['Midsem', 'Endsem', 'Quiz 1', 'Quiz 2', 'Assignment 1', 'Notes', 'Slides', 'Textbook'];

export default function UploadForm({ semester, onUploaded }: { semester: number; onUploaded: () => void }) {
  const [open, setOpen] = useState(false);
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [anonymous, setAnonymous] = useState(false);
  const [file, setFile] = useState<File | null>(null);
  const [done, setDone] = useState('');
  const picker = useRef<HTMLInputElement>(null);

  const form = useForm(
    async () => {
      if (!file) throw new ApiError(400, 'Choose a file first.', { file: 'Choose a file.' });
      await uploadFile(semester, { name, description, anonymous, file });
    },
    () => {
      setDone(name);
      setName('');
      setDescription('');
      setFile(null);
      setOpen(false);
      onUploaded();
    },
  );

  // Not while it's sending, as Cancel isn't either.
  useBackHandler(open, () => {
    if (!form.busy) setOpen(false);
  });

  if (!open) {
    return (
      <Stack spacing={1.5} sx={{ alignItems: 'start' }}>
        {done && <Alert severity="success" sx={{ width: '100%' }}>Added {done}. Thank you!</Alert>}
        <Button variant="contained" startIcon={<UploadIcon />} onClick={() => { setDone(''); form.clear(); setOpen(true); }}>
          Add a file
        </Button>
      </Stack>
    );
  }

  return (
    <Paper variant="outlined" sx={{ p: 2 }}>
      <Stack spacing={2}>
        <Typography variant="h2">Add a file</Typography>
        <Form onSubmit={form.submit} busy={form.busy} error={form.error} submitLabel="Add to the archive">
          <div>
            <input
              ref={picker}
              type="file"
              accept={UPLOAD_TYPES}
              hidden
              aria-label="File"
              onChange={(event) => {
                setFile(event.target.files?.[0] ?? null);
                // So that picking the same file again still counts.
                event.target.value = '';
              }}
            />
            <Button variant="outlined" onClick={() => picker.current?.click()}>
              {file ? 'Choose another file' : 'Choose a file'}
            </Button>
            <FormHelperText error={Boolean(form.fields.file)} sx={{ overflowWrap: 'anywhere' }}>
              {form.fields.file ?? (file ? `${file.name} (${formatSize(file.size)})` : 'A PDF, image or document, up to 50 MB')}
            </FormHelperText>
          </div>
          <Field
            label="What is it?"
            placeholder="Midsem"
            value={name}
            onChange={setName}
            error={form.fields.name}
            slotProps={{ htmlInput: { maxLength: 64, list: 'file-names' } }}
          />
          <datalist id="file-names">{NAMES.map((each) => <option key={each} value={each} />)}</datalist>
          <Field
            label="Anything to add?"
            required={false}
            value={description}
            onChange={setDescription}
            error={form.fields.description}
            slotProps={{ htmlInput: { maxLength: 1000 } }}
          />
          <div>
            <FormControlLabel
              control={<Checkbox checked={anonymous} onChange={(_, checked) => setAnonymous(checked)} />}
              label="Upload anonymously"
            />
            <FormHelperText sx={{ mt: 0 }}>
              {anonymous
                ? "Your name won't be shown, and the file won't count on the leaderboard. Moderators can still see who added it."
                : 'Your name is shown with the file.'}
            </FormHelperText>
          </div>
        </Form>
        <Button onClick={() => setOpen(false)} disabled={form.busy}>Cancel</Button>
      </Stack>
    </Paper>
  );
}
