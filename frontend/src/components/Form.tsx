import Alert from '@mui/material/Alert';
import Button from '@mui/material/Button';
import Stack from '@mui/material/Stack';
import { useEffect, useRef, type FormEvent, type ReactNode } from 'react';

interface Props {
  onSubmit: () => void;
  busy: boolean;
  error?: string;
  submitLabel: string;
  children: ReactNode;
}

export default function Form({ onSubmit, busy, error, submitLabel, children }: Props) {
  // The button can be far below the error.
  const alert = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (error) alert.current?.scrollIntoView({ block: 'center' });
  }, [error]);

  const handleSubmit = (event: FormEvent) => {
    event.preventDefault();
    if (!busy) onSubmit();
  };

  return (
    <Stack component="form" spacing={2.5} onSubmit={handleSubmit}>
      {error && <Alert ref={alert} severity="error">{error}</Alert>}
      {children}
      <Button type="submit" variant="contained" size="large" disabled={busy}>
        {busy ? 'Please wait…' : submitLabel}
      </Button>
    </Stack>
  );
}
