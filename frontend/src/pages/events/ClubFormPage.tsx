import Skeleton from '@mui/material/Skeleton';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import { useState } from 'react';
import { Navigate, useParams } from 'react-router-dom';
import { changeClub, type Club } from '../../api/events';
import BackLink from '../../components/BackLink';
import { Field } from '../../components/Fields';
import Form from '../../components/Form';
import LoadError from '../../components/LoadError';
import PhotoField, { type Photo } from '../../components/posts/PhotoField';
import { useForm } from '../../components/useForm';
import { useGoBack } from '../../navigation/navStore';
import { useClub, useRefreshEvents } from './useEvents';

/** Loads the club in the page's address, then shows the form for it. */
export default function EditClubPage() {
  const id = Number(useParams().id);
  const { club, error, refetch } = useClub(id);
  if (error) return <LoadError message={error} onRetry={refetch} />;
  if (!club) return <Skeleton variant="rounded" height={320} />;
  if (!club.manages) return <Navigate to={`/events/clubs/${id}`} replace />;
  return <ClubForm club={club} />;
}

function ClubForm({ club }: { club: Club }) {
  const goBack = useGoBack();
  const refresh = useRefreshEvents();
  const [about, setAbout] = useState(club.about);
  const [logo, setLogo] = useState<Photo>(club.logo);
  const form = useForm(
    async () => {
      // A path is the logo that's there already, so there's nothing to send.
      await changeClub(club.id, { about, ...(typeof logo !== 'string' && { logo }) });
      await refresh();
      goBack(`/events/clubs/${club.id}`);
    },
    () => {},
  );

  return (
    <Stack spacing={2.5}>
      <BackLink to={`/events/clubs/${club.id}`}>{club.name}</BackLink>
      <div>
        <Typography variant="h1">{club.name}</Typography>
        <Typography color="text.secondary">Moderators change a club's name and who manages it.</Typography>
      </div>
      <Form onSubmit={form.submit} busy={form.busy} error={form.error} submitLabel="Save">
        <Field
          label="About the club (optional)"
          required={false}
          multiline
          minRows={4}
          slotProps={{ htmlInput: { maxLength: 2000 } }}
          value={about}
          onChange={setAbout}
          error={form.fields.about}
        />
        <Typography variant="h2">Logo</Typography>
        <PhotoField value={logo} onChange={setLogo} error={form.fields.logo} optional />
      </Form>
    </Stack>
  );
}
