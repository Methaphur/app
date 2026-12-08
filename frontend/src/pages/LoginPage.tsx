import Link from '@mui/material/Link';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import { useState } from 'react';
import { Link as RouterLink, useLocation } from 'react-router-dom';
import { login } from '../api/auth';
import { EmailField, Field } from '../components/Fields';
import Form from '../components/Form';
import { useAfterLogin } from '../components/login';
import { useForm } from '../components/useForm';

export default function LoginPage() {
  const location = useLocation();
  const onLogin = useAfterLogin();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const form = useForm(
    () => login({ email, password }),
    onLogin,
  );

  return (
    <Stack spacing={3}>
      <Typography variant="h1">Log in</Typography>
      <Form onSubmit={form.submit} busy={form.busy} error={form.error} submitLabel="Log in">
        <EmailField value={email} onChange={setEmail} error={form.fields.email} autoComplete="username" />
        <Field
          label="Password"
          type="password"
          autoComplete="current-password"
          value={password}
          onChange={setPassword}
          error={form.fields.password}
        />
      </Form>
      <Stack direction="row" sx={{ justifyContent: 'space-between' }}>
        <Link component={RouterLink} to="/signup" state={location.state}>Create an account</Link>
        <Link component={RouterLink} to="/reset" state={location.state}>Forgot password?</Link>
      </Stack>
    </Stack>
  );
}
