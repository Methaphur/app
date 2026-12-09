import BackIcon from '@mui/icons-material/ArrowBack';
import Button from '@mui/material/Button';
import type { MouseEvent } from 'react';
import { Link } from 'react-router-dom';
import { useGoBack } from '../navigation/navStore';

/** A way to `to`, going back if that's where this page was opened from. */
export default function BackLink({ to, children }: { to: string; children: string }) {
  const goBack = useGoBack();
  return (
    <Button
      component={Link}
      to={to}
      // Still a link, so that it can be opened in a new tab.
      onClick={(event: MouseEvent) => {
        if (event.ctrlKey || event.metaKey || event.shiftKey || event.button !== 0) return;
        event.preventDefault();
        goBack(to);
      }}
      startIcon={<BackIcon />}
      sx={{ alignSelf: 'start', ml: -1 }}
    >
      {children}
    </Button>
  );
}
