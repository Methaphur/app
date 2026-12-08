import Alert from '@mui/material/Alert';
import Button from '@mui/material/Button';
import Stack from '@mui/material/Stack';
import type { FormEvent, ReactNode } from 'react';

interface Props {
  onSubmit: () => void;
  busy: boolean;
  error?: string;
  submitLabel: string;
  children: ReactNode;
}

export default function Form({ onSubmit, busy, error, submitLabel, children }: Props) {
  const handleSubmit = (event: FormEvent) => {
    event.preventDefault();
    if (!busy) onSubmit();
  };

  return (
    <Stack component="form" spacing={2.5} onSubmit={handleSubmit}>
      {error && <Alert severity="error">{error}</Alert>}
      {children}
      <Button type="submit" variant="contained" size="large" disabled={busy}>
        {busy ? 'Please wait…' : submitLabel}
      </Button>
    </Stack>
  );
}
