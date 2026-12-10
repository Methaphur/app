import MenuItem from '@mui/material/MenuItem';
import Stack from '@mui/material/Stack';
import { DURATION_UNITS } from '../../api/trading';
import { Field } from '../../components/Fields';

interface FieldProps {
  value: string;
  onChange: (value: string) => void;
}

/** How long an auction lasts. */
export default function DurationField({ amount, unit, error }: { amount: FieldProps; unit: FieldProps; error?: string }) {
  return (
    <Stack direction="row" spacing={1.5}>
      <Field
        label="How long it lasts"
        helperText="From 10 minutes to 30 days"
        slotProps={{ htmlInput: { inputMode: 'numeric', pattern: '[0-9]{1,5}', title: 'A whole number' } }}
        value={amount.value}
        onChange={amount.onChange}
        error={error}
      />
      <Field select label="Unit" value={unit.value} onChange={unit.onChange} sx={{ maxWidth: 130 }}>
        {Object.keys(DURATION_UNITS).map((name) => <MenuItem key={name} value={name}>{name}</MenuItem>)}
      </Field>
    </Stack>
  );
}
