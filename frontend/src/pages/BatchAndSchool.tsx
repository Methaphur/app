import Alert from '@mui/material/Alert';
import MenuItem from '@mui/material/MenuItem';
import Paper from '@mui/material/Paper';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { updateProfile } from '../api/auth';
import { getCourses } from '../api/archive';
import { Field } from '../components/Fields';
import { useMe } from '../components/useMe';

// NISER's first batch joined in 2007.
const FIRST_BATCH = 2007;
const years = Array.from({ length: new Date().getFullYear() - FIRST_BATCH + 1 }, (_, index) => new Date().getFullYear() - index);

/** On the You page. The archive uses them to show what others in the same batch open. */
export default function BatchAndSchool() {
  const queryClient = useQueryClient();
  const { data: me } = useMe();
  const { data: archive } = useQuery({ queryKey: ['archive', 'courses'], queryFn: getCourses });
  const save = useMutation({
    mutationFn: updateProfile,
    onSuccess: (updated) => {
      queryClient.setQueryData(['me', updated.id], updated);
      queryClient.invalidateQueries({ queryKey: ['archive', 'popular'] });
    },
  });
  if (!me) return null;

  // What's being saved shows at once.
  const batch = save.isPending && save.variables.batch !== undefined ? save.variables.batch : me.batch;
  const school = save.isPending && save.variables.school !== undefined ? save.variables.school : me.school;

  return (
    <Stack spacing={1}>
      <div>
        <Typography variant="h2">Batch and school</Typography>
        <Typography variant="body2" color="text.secondary">
          Optional. The archive uses them to show what others in your batch are opening.
        </Typography>
      </div>
      <Paper variant="outlined" sx={{ p: 2 }}>
        <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
          <Field
            select
            label="Year you joined"
            required={false}
            value={batch === null ? '' : String(batch)}
            onChange={(value) => save.mutate({ batch: value ? Number(value) : null })}
          >
            <MenuItem value="">Not saying</MenuItem>
            {years.map((year) => (
              <MenuItem key={year} value={String(year)}>{year} (B{String(year % 100).padStart(2, '0')})</MenuItem>
            ))}
          </Field>
          <Field
            select
            label="School"
            required={false}
            value={archive?.schools.some(({ abbr }) => abbr === school) ? school : ''}
            onChange={(value) => save.mutate({ school: value })}
          >
            <MenuItem value="">Not saying</MenuItem>
            {archive?.schools.map(({ abbr, name }) => <MenuItem key={abbr} value={abbr}>{name}</MenuItem>)}
          </Field>
        </Stack>
      </Paper>
      {save.error && <Alert severity="error">That wasn't saved. {save.error.message}</Alert>}
    </Stack>
  );
}
