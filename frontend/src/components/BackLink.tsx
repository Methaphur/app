import BackIcon from '@mui/icons-material/ArrowBack';
import Button from '@mui/material/Button';
import { Link } from 'react-router-dom';

export default function BackLink({ to, children }: { to: string; children: string }) {
  return (
    <Button component={Link} to={to} startIcon={<BackIcon />} sx={{ alignSelf: 'start', ml: -1 }}>
      {children}
    </Button>
  );
}
