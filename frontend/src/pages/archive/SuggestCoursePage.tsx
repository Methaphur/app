import MenuItem from '@mui/material/MenuItem';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { addCourse, getCourses } from '../../api/archive';
import BackLink from '../../components/BackLink';
import { Field } from '../../components/Fields';
import Form from '../../components/Form';
import { useForm } from '../../components/useForm';

export default function SuggestCoursePage() {
  const [code, setCode] = useState('');
  const [name, setName] = useState('');
  const [school, setSchool] = useState('');
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { data } = useQuery({ queryKey: ['archive', 'courses'], queryFn: getCourses });
  const form = useForm(
    () => addCourse({ code, name, school }),
    async ({ code: added }) => {
      await queryClient.invalidateQueries({ queryKey: ['archive'] });
      // Straight to it, to add a semester. Back then skips this form.
      navigate(`/archive/${encodeURIComponent(added)}`, { replace: true });
    },
  );

  return (
    <Stack spacing={2.5}>
      <BackLink to="/archive">Archive</BackLink>
      <Typography variant="h1">Add a course</Typography>
      <Form onSubmit={form.submit} busy={form.busy} error={form.error} submitLabel="Add it">
        <Field
          label="Course code"
          placeholder="MTH101"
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
    </Stack>
  );
}
