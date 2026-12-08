import Alert from '@mui/material/Alert';
import Button from '@mui/material/Button';

export default function LoadError({ message, onRetry }: { message: string; onRetry: () => void }) {
  return (
    <Alert severity="error" action={<Button color="inherit" size="small" onClick={onRetry}>Try again</Button>}>
      {message}
    </Alert>
  );
}
