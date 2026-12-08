import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';

export default function ComingSoon({ title, about }: { title: string; about: string }) {
  return (
    <Stack spacing={1}>
      <Typography variant="h1">{title}</Typography>
      <Typography>{about}</Typography>
      <Typography color="text.secondary">We're still building this.</Typography>
    </Stack>
  );
}
