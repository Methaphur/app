import Button from '@mui/material/Button';
import Link from '@mui/material/Link';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import { useState } from 'react';
import { Link as RouterLink, useLocation } from 'react-router-dom';
import { confirmReset, requestResetCode } from '../api/auth';
import { CodeField, EmailField, NewPasswordField } from '../components/Fields';
import Form from '../components/Form';
import { useAfterLogin } from '../components/login';
import { useForm } from '../components/useForm';

export default function ResetPage() {
  const location = useLocation();
  const onLogin = useAfterLogin();
  const [email, setEmail] = useState('');
  const [code, setCode] = useState('');
  const [password, setPassword] = useState('');
  const [codeSent, setCodeSent] = useState(false);

  const request = useForm(
    () => requestResetCode(email),
    () => setCodeSent(true),
  );
  const confirm = useForm(
    () => confirmReset({ email, code, password }),
    onLogin,
  );

  const startAgain = () => {
    setCodeSent(false);
    setCode('');
    confirm.clear();
  };

  if (codeSent) {
    return (
      <Stack spacing={3}>
        <Typography variant="h1">Set a new password</Typography>
        <Typography>
          If <strong>{email}</strong> has an account, we've sent it a code. It can take a minute to arrive.
        </Typography>
        <Form key="code" onSubmit={confirm.submit} busy={confirm.busy} error={confirm.error} submitLabel="Set password and log in">
          <CodeField value={code} onChange={setCode} error={confirm.fields.code} />
          <NewPasswordField label="New password" value={password} onChange={setPassword} error={confirm.fields.password} />
        </Form>
        <Button onClick={startAgain} sx={{ alignSelf: 'start' }}>Change email or resend</Button>
      </Stack>
    );
  }

  return (
    <Stack spacing={3}>
      <Typography variant="h1">Forgot your password?</Typography>
      <Form key="email" onSubmit={request.submit} busy={request.busy} error={request.error} submitLabel="Send me a code">
        <EmailField value={email} onChange={setEmail} error={request.fields.email} />
      </Form>
      <Link component={RouterLink} to="/login" state={location.state}>Back to log in</Link>
    </Stack>
  );
}
