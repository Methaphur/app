import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import { Field } from '../Fields';

interface FieldProps {
  value: string;
  onChange: (value: string) => void;
  error?: string;
}

/** Ways to reach someone, besides the email that's always shown. */
export default function ContactFields({ phone, other }: { phone: FieldProps; other: FieldProps }) {
  return (
    <Stack spacing={2} component="section">
      <div>
        <Typography variant="h2">How can people reach you?</Typography>
        <Typography variant="body2" color="text.secondary">
          Anyone using the app will see your name and email, even without logging in, and whatever you add here.
        </Typography>
      </div>
      <Field
        label="Phone number (optional)"
        type="tel"
        autoComplete="tel"
        required={false}
        slotProps={{ htmlInput: { maxLength: 20 } }}
        {...phone}
      />
      <Field
        label="Anything else (optional)"
        placeholder="Your room number or Telegram name"
        required={false}
        slotProps={{ htmlInput: { maxLength: 200 } }}
        {...other}
      />
    </Stack>
  );
}
