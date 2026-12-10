import DownIcon from '@mui/icons-material/ArrowDownward';
import UpIcon from '@mui/icons-material/ArrowUpward';
import CropIcon from '@mui/icons-material/CropRotate';
import CameraIcon from '@mui/icons-material/PhotoCameraOutlined';
import RemoveIcon from '@mui/icons-material/Close';
import UploadIcon from '@mui/icons-material/UploadFileOutlined';
import Alert from '@mui/material/Alert';
import Button from '@mui/material/Button';
import Checkbox from '@mui/material/Checkbox';
import FormControlLabel from '@mui/material/FormControlLabel';
import FormHelperText from '@mui/material/FormHelperText';
import IconButton from '@mui/material/IconButton';
import List from '@mui/material/List';
import ListItem from '@mui/material/ListItem';
import ListItemText from '@mui/material/ListItemText';
import Paper from '@mui/material/Paper';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import { useRef, useState } from 'react';
import {
  formatSize, isPhoto, MAX_UPLOAD_BYTES, move, namedAsPhoto, PHOTO_TYPES, UPLOAD_TYPES, uploadFile, uploadProblem,
} from '../../api/archive';
import { ApiError } from '../../api/client';
import { Field } from '../../components/Fields';
import PhotoEditor from '../../components/PhotoEditor';
import Form from '../../components/Form';
import { useForm } from '../../components/useForm';
import { useBackHandler } from '../../navigation/back';
import { HAS_CAMERA_APP } from '../../utils/device';
import { photosToPdf } from './photoPdf';

const NAMES = ['Midsem', 'Endsem', 'Quiz 1', 'Quiz 2', 'Assignment 1', 'Notes', 'Slides', 'Textbook'];

export default function UploadForm({ semester, onUploaded }: { semester: number; onUploaded: () => void }) {
  const [open, setOpen] = useState(false);
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [anonymous, setAnonymous] = useState(false);
  // One file of any kind, or photos of a paper's pages. Photos always become a PDF.
  const [files, setFiles] = useState<File[]>([]);
  const [progress, setProgress] = useState('');
  const [done, setDone] = useState('');
  // The page being cropped or rotated, if any.
  const [editing, setEditing] = useState<number | null>(null);
  const picker = useRef<HTMLInputElement>(null);
  const adder = useRef<HTMLInputElement>(null);
  const camera = useRef<HTMLInputElement>(null);
  const pages = files.length > 1;
  const asPdf = files.length > 0 && files.every(isPhoto);
  const problem = uploadProblem(files);

  const form = useForm(
    async () => {
      if (files.length === 0) throw new ApiError(400, 'Choose a file first.', { file: 'Choose a file.' });
      if (problem) throw new ApiError(400, problem, { file: problem });
      let file = files[0];
      if (asPdf) {
        try {
          file = await photosToPdf(files, (made) => setProgress(`Making the PDF: page ${made} of ${files.length}`));
        } catch (error) {
          const message = error instanceof Error ? error.message : "We couldn't make the PDF.";
          throw new ApiError(400, message, { file: message });
        } finally {
          setProgress('');
        }
        if (file.size > MAX_UPLOAD_BYTES) {
          throw new ApiError(400, 'The PDF is too big. Try fewer photos at a time.', { file: 'The PDF is over 50 MB.' });
        }
      }
      setProgress('Uploading');
      try {
        await uploadFile(semester, { name, description, anonymous, file });
      } finally {
        setProgress('');
      }
    },
    () => {
      setDone(name);
      setName('');
      setDescription('');
      setFiles([]);
      setOpen(false);
      onUploaded();
    },
  );

  const picked = (list: FileList | null, keep: File[]) => {
    setFiles([...keep, ...Array.from(list ?? [], namedAsPhoto)]);
    form.clear();
  };

  const helper = form.fields.file ?? problem ?? '';
  const describe = pages
    ? `These ${files.length} photos will become one PDF, in this order.`
    : asPdf
      ? 'This photo will become a PDF.'
      : files.length === 1
        ? `${files[0].name} (${formatSize(files[0].size)})`
        : HAS_CAMERA_APP
          ? 'A PDF, photos or a document, up to 50 MB. Photos, picked or taken, become a PDF, one page each.'
          : 'A PDF, photos or a document, up to 50 MB. Photos become a PDF, one page each.';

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
              multiple
              hidden
              aria-label="File"
              onChange={(event) => {
                picked(event.target.files, []);
                // So that picking the same file again still counts.
                event.target.value = '';
              }}
            />
            <input
              ref={adder}
              type="file"
              accept={PHOTO_TYPES}
              multiple
              hidden
              aria-label="More photos"
              onChange={(event) => {
                picked(event.target.files, files);
                event.target.value = '';
              }}
            />
            {HAS_CAMERA_APP && (
              <input
                ref={camera}
                type="file"
                // Opening the camera in the Android app takes exactly "image/*".
                accept="image/*"
                capture="environment"
                hidden
                aria-label="Take a photo"
                onChange={(event) => {
                  // Each photo is a page, after any picked already. A document is replaced.
                  picked(event.target.files, files.every(isPhoto) ? files : []);
                  event.target.value = '';
                }}
              />
            )}
            <Stack direction="row" spacing={1} useFlexGap sx={{ flexWrap: 'wrap' }}>
              <Button variant="outlined" onClick={() => picker.current?.click()} disabled={form.busy}>
                {files.length ? 'Choose again' : 'Choose files'}
              </Button>
              {HAS_CAMERA_APP && (
                <Button variant="outlined" startIcon={<CameraIcon />} onClick={() => camera.current?.click()} disabled={form.busy}>
                  {asPdf ? 'Take another photo' : 'Take a photo'}
                </Button>
              )}
              {asPdf && (
                <Button onClick={() => adder.current?.click()} disabled={form.busy}>Add more photos</Button>
              )}
            </Stack>
            {asPdf && (
              <List dense disablePadding sx={{ mt: 1.5, border: 1, borderColor: 'divider', borderRadius: 1 }}>
                {files.map((file, index) => (
                  <ListItem
                    key={`${index}-${file.name}`}
                    divider={index < files.length - 1}
                    sx={{ pr: pages ? 21 : 10 }}
                    secondaryAction={
                      <>
                        <IconButton size="small" aria-label={`Crop or rotate page ${index + 1}`} disabled={form.busy}
                          onClick={() => setEditing(index)}>
                          <CropIcon fontSize="small" />
                        </IconButton>
                        {pages && (
                          <>
                            <IconButton size="small" aria-label={`Move page ${index + 1} up`} disabled={form.busy || index === 0}
                              onClick={() => setFiles(move(files, index, -1))}>
                              <UpIcon fontSize="small" />
                            </IconButton>
                            <IconButton size="small" aria-label={`Move page ${index + 1} down`}
                              disabled={form.busy || index === files.length - 1}
                              onClick={() => setFiles(move(files, index, 1))}>
                              <DownIcon fontSize="small" />
                            </IconButton>
                          </>
                        )}
                        <IconButton size="small" aria-label={`Remove page ${index + 1}`} disabled={form.busy}
                          onClick={() => setFiles(files.filter((_, at) => at !== index))}>
                          <RemoveIcon fontSize="small" />
                        </IconButton>
                      </>
                    }
                  >
                    <ListItemText
                      primary={`Page ${index + 1}`}
                      secondary={file.name}
                      secondaryTypographyProps={{ noWrap: true }}
                    />
                  </ListItem>
                ))}
              </List>
            )}
            {editing !== null && files[editing] && (
              <PhotoEditor
                file={files[editing]}
                onDone={(edited) => {
                  setFiles(files.map((file, at) => (at === editing ? edited : file)));
                  setEditing(null);
                }}
                onClose={() => setEditing(null)}
              />
            )}
            <FormHelperText error={Boolean(helper)} sx={{ overflowWrap: 'anywhere' }}>
              {helper || progress || describe}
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
