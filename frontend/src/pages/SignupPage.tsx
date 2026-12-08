import Button from '@mui/material/Button';
import Link from '@mui/material/Link';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import { useState } from 'react';
import { Link as RouterLink, useLocation } from 'react-router-dom';
import { confirmSignup, requestSignupCode } from '../api/auth';
import { CodeField, EmailField, Field, NewPasswordField } from '../components/Fields';
import Form from '../components/Form';
import { useAfterLogin } from '../components/login';
import { useForm } from '../components/useForm';

export default function SignupPage() {
  const location = useLocation();
  const onLogin = useAfterLogin();
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [code, setCode] = useState('');
  const [codeSent, setCodeSent] = useState(false);

  const details = useForm(
    () => requestSignupCode({ name, email, password }),
    () => setCodeSent(true),
  );
  const confirm = useForm(
    () => confirmSignup({ name, email, password, code }),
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
        <Typography variant="h1">Check your email</Typography>
        <Typography>
          We've sent a code to <strong>{email}</strong>. It can take a minute to arrive.
        </Typography>
        <Form key="code" onSubmit={confirm.submit} busy={confirm.busy} error={confirm.error} submitLabel="Create account">
          <CodeField value={code} onChange={setCode} error={confirm.fields.code} />
        </Form>
        <Button onClick={startAgain} sx={{ alignSelf: 'start' }}>Change details or resend</Button>
      </Stack>
    );
  }

  return (
    <Stack spacing={3}>
      <Typography variant="h1">Create an account</Typography>
      <Form key="details" onSubmit={details.submit} busy={details.busy} error={details.error} submitLabel="Send me a code">
        <Field label="Name" autoComplete="name" value={name} onChange={setName} error={details.fields.name} />
        <EmailField
          label="NISER email"
          placeholder="you@niser.ac.in"
          value={email}
          onChange={setEmail}
          error={details.fields.email}
        />
        <NewPasswordField value={password} onChange={setPassword} error={details.fields.password} />
      </Form>
      <Link component={RouterLink} to="/login" state={location.state}>I already have an account</Link>
    </Stack>
  );
}
