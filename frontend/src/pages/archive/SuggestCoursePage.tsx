import Alert from '@mui/material/Alert';
import MenuItem from '@mui/material/MenuItem';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import { useQuery } from '@tanstack/react-query';
import { useState } from 'react';
import { getCourses, suggestCourse } from '../../api/archive';
import BackLink from '../../components/BackLink';
import { Field } from '../../components/Fields';
import Form from '../../components/Form';
import { useForm } from '../../components/useForm';

export default function SuggestCoursePage() {
  const [code, setCode] = useState('');
  const [name, setName] = useState('');
  const [school, setSchool] = useState('');
  const [sent, setSent] = useState(false);
  const { data } = useQuery({ queryKey: ['archive', 'courses'], queryFn: getCourses });
  const form = useForm(() => suggestCourse({ code, name, school }), () => setSent(true));

  return (
    <Stack spacing={2.5}>
      <BackLink to="/archive">Archive</BackLink>
      <Typography variant="h1">Suggest a course</Typography>
      {sent ? (
        <Alert severity="success">Thank you! {code.toUpperCase()} will appear once a moderator approves it.</Alert>
      ) : (
        <Form onSubmit={form.submit} busy={form.busy} error={form.error} submitLabel="Suggest it">
          <Field
            label="Course code"
            placeholder="M101"
            value={code}
            onChange={setCode}
            error={form.fields.code}
            slotProps={{ htmlInput: { maxLength: 6, autoCapitalize: 'characters' } }}
          />
          <Field label="Course name" value={name} onChange={setName} error={form.fields.name} slotProps={{ htmlInput: { maxLength: 128 } }} />
          <Field select label="School" value={school} onChange={setSchool} error={form.fields.school}>
            {(data?.schools ?? []).map((each) => <MenuItem key={each.abbr} value={each.abbr}>{each.name}</MenuItem>)}
          </Field>
        </Form>
      )}
    </Stack>
  );
}
