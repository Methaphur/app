import InputAdornment from '@mui/material/InputAdornment';
import type { ComponentProps } from 'react';
import { Field } from './Fields';

export default function RupeeField(props: ComponentProps<typeof Field>) {
  return (
    <Field
      slotProps={{
        htmlInput: { inputMode: 'numeric', pattern: '[0-9]{1,7}', title: 'A whole number of rupees' },
        input: { startAdornment: <InputAdornment position="start">₹</InputAdornment> },
      }}
      {...props}
    />
  );
}
