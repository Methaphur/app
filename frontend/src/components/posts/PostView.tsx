import Alert from '@mui/material/Alert';
import Box from '@mui/material/Box';
import Button from '@mui/material/Button';
import Link from '@mui/material/Link';
import Paper from '@mui/material/Paper';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import { Fragment, type ReactNode } from 'react';
import { Link as RouterLink, useLocation } from 'react-router-dom';
import { serverUrl } from '../../api/client';
import type { Post, Section } from '../../api/posts';
import OwnerActions from './OwnerActions';

interface Props {
  section: Section;
  post: Post;
  title: string;
  /** What it's about, such as "Lost: Keys". Used as the subject of emails. */
  subject: string;
  facts: Record<string, string>;
  /** "Contact the seller", for example. */
  contactTitle: string;
  finished: boolean;
  finishedField: 'claimed' | 'sold';
  children?: ReactNode;
}

/** One post in full. */
export default function PostView({ section, post, title, subject, facts, contactTitle, finished, finishedField, children }: Props) {
  return (
    <>
      {post.hidden && <Alert severity="warning">A moderator has hidden this, so only you can see it.</Alert>}
      {finished && <Alert severity="success">This has been {finishedField}.</Alert>}
      {post.photo && (
        <Box
          component="img"
          src={serverUrl(post.photo)}
          alt={`Photo of ${title}`}
          sx={{ width: '100%', maxHeight: '60vh', objectFit: 'contain', borderRadius: 1, bgcolor: 'action.hover' }}
        />
      )}
      <div>
        <Typography variant="h1" sx={{ overflowWrap: 'anywhere' }}>{title}</Typography>
        {children}
      </div>
      <Box component="dl" sx={{ m: 0, display: 'grid', gridTemplateColumns: 'auto 1fr', columnGap: 3, rowGap: 0.5 }}>
        {Object.entries(facts).map(([name, value]) => (
          <Fragment key={name}>
            <Typography component="dt" color="text.secondary">{name}</Typography>
            <Typography component="dd" sx={{ m: 0, overflowWrap: 'anywhere' }}>{value}</Typography>
          </Fragment>
        ))}
      </Box>
      <Typography sx={{ whiteSpace: 'pre-wrap', overflowWrap: 'anywhere' }}>{post.description}</Typography>
      {post.mine
        ? <OwnerActions section={section} id={post.id} finished={finished} finishedField={finishedField} />
        : <Contact title={contactTitle} subject={subject} contact={post.contact} />}
    </>
  );
}

function Contact({ title, subject, contact }: { title: string; subject: string; contact: Post['contact'] }) {
  const { pathname } = useLocation();
  return (
    <Paper variant="outlined" component="section" sx={{ p: 2 }}>
      <Typography variant="h2" gutterBottom>{title}</Typography>
      {contact ? (
        <>
          <Typography sx={{ overflowWrap: 'anywhere' }}>{contact.name}</Typography>
          <Link
            href={`mailto:${contact.email}?subject=${encodeURIComponent(subject)}`}
            sx={{ overflowWrap: 'anywhere' }}
          >
            {contact.email}
          </Link>
        </>
      ) : (
        <Stack spacing={1.5} sx={{ alignItems: 'start' }}>
          <Typography>Log in to see who posted this.</Typography>
          <Button variant="contained" component={RouterLink} to="/login" state={{ from: pathname }}>Log in</Button>
        </Stack>
      )}
    </Paper>
  );
}
