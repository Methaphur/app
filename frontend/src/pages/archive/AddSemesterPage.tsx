import MenuItem from '@mui/material/MenuItem';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import { useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { addSemester, currentSemester, SEASONS } from '../../api/archive';
import BackLink from '../../components/BackLink';
import { Field } from '../../components/Fields';
import Form from '../../components/Form';
import { useForm } from '../../components/useForm';

export default function AddSemesterPage() {
  const { code = '' } = useParams();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  // Usually it's the semester that's running now.
  const [sem, setSem] = useState(() => currentSemester().sem);
  const [year, setYear] = useState(() => currentSemester().year);
  const [instructor, setInstructor] = useState('');
  const form = useForm(
    () => addSemester(code, { sem, year, instructor }),
    async ({ id }) => {
      await queryClient.invalidateQueries({ queryKey: ['archive'] });
      // Straight to it, to add files. Back then skips this form.
      navigate(`/archive/${encodeURIComponent(code)}/${id}`, { replace: true });
    },
  );

  return (
    <Stack spacing={2.5}>
      <BackLink to={`/archive/${encodeURIComponent(code)}`}>{code}</BackLink>
      <Typography variant="h1">Add a semester of {code}</Typography>
      <Form onSubmit={form.submit} busy={form.busy} error={form.error} submitLabel="Add it">
        <Field select label="Semester" value={sem} onChange={setSem} error={form.fields.sem}>
          {Object.entries(SEASONS).map(([value, label]) => <MenuItem key={value} value={value}>{label}</MenuItem>)}
        </Field>
        <Field
          label="Year"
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
    </Stack>
  );
}
