import Alert from '@mui/material/Alert';
import MenuItem from '@mui/material/MenuItem';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import { useState } from 'react';
import { useParams } from 'react-router-dom';
import { SEASONS, suggestSemester } from '../../api/archive';
import BackLink from '../../components/BackLink';
import { Field } from '../../components/Fields';
import Form from '../../components/Form';
import { useForm } from '../../components/useForm';

export default function AddSemesterPage() {
  const { code = '' } = useParams();
  const [sem, setSem] = useState('');
  const [year, setYear] = useState('');
  const [instructor, setInstructor] = useState('');
  const [sent, setSent] = useState(false);
  const form = useForm(() => suggestSemester(code, { sem, year, instructor }), () => setSent(true));

  return (
    <Stack spacing={2.5}>
      <BackLink to={`/archive/${encodeURIComponent(code)}`}>{code}</BackLink>
      <Typography variant="h1">Suggest a semester of {code}</Typography>
      {sent ? (
        <Alert severity="success">Thank you! You can add files to it once a moderator approves it.</Alert>
      ) : (
        <Form onSubmit={form.submit} busy={form.busy} error={form.error} submitLabel="Suggest it">
          <Field select label="Semester" value={sem} onChange={setSem} error={form.fields.sem}>
            {Object.entries(SEASONS).map(([value, label]) => <MenuItem key={value} value={value}>{label}</MenuItem>)}
          </Field>
          <Field
            label="Year"
            placeholder={String(new Date().getFullYear())}
            value={year}
            onChange={setYear}
            error={form.fields.year}
            slotProps={{ htmlInput: { inputMode: 'numeric', maxLength: 4 } }}
          />
          <Field
            label="Instructor"
            value={instructor}
            onChange={setInstructor}
            error={form.fields.instructor}
            slotProps={{ htmlInput: { maxLength: 512 } }}
          />
        </Form>
      )}
    </Stack>
  );
}
