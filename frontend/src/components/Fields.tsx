import TextField, { type TextFieldProps } from '@mui/material/TextField';

type Props = Omit<TextFieldProps, 'onChange' | 'error'> & {
  value: string;
  onChange: (value: string) => void;
  error?: string;
};

export function Field({ value, onChange, error, helperText, ...rest }: Props) {
  return (
    <TextField
      fullWidth
      required
      value={value}
      onChange={(event) => onChange(event.target.value)}
      error={Boolean(error)}
      helperText={error ?? helperText}
      {...rest}
    />
  );
}

export function EmailField(props: Props) {
  return <Field label="Email" type="email" autoComplete="email" {...props} />;
}

export function NewPasswordField(props: Props) {
  return (
    <Field
      label="Password"
      type="password"
      autoComplete="new-password"
      helperText="At least 8 characters, and not just numbers"
      {...props}
    />
  );
}

export function CodeField({ onChange, ...props }: Props) {
  return (
    <Field
      label="6-digit code"
      autoComplete="one-time-code"
      autoFocus
      slotProps={{ htmlInput: { inputMode: 'numeric', pattern: '[0-9]{6}', title: 'The 6 digits from the email' } }}
      onChange={(value) => onChange(value.replace(/\D/g, '').slice(0, 6))}
      {...props}
    />
  );
}
