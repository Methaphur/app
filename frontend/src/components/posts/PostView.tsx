import Alert from '@mui/material/Alert';
import Box from '@mui/material/Box';
import Link from '@mui/material/Link';
import Paper from '@mui/material/Paper';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import { Fragment, type ReactNode } from 'react';
import { serverUrl } from '../../api/client';
import type { Contact, Post, Section } from '../../api/posts';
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
  finishedField: 'claimed' | 'sold' | 'closed';
  canFinish?: boolean;
  children?: ReactNode;
  /** Shown below the description. */
  more?: ReactNode;
}

/** One post in full. */
export default function PostView({ section, post, title, subject, facts, contactTitle, finished, finishedField, canFinish = true, children, more }: Props) {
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
      {more}
      {post.contact && (
        <ContactCard title={post.mine ? 'How people can reach you' : contactTitle} subject={subject} contact={post.contact} />
      )}
      {post.mine && (
        <OwnerActions section={section} id={post.id} finished={finished} finishedField={finishedField} canFinish={canFinish} />
      )}
    </>
  );
}

function ContactCard({ title, subject, contact }: { title: string; subject: string; contact: Contact }) {
  return (
    <Paper variant="outlined" component="section" sx={{ p: 2, overflowWrap: 'anywhere' }}>
      <Typography variant="h2" gutterBottom>{title}</Typography>
      <Stack spacing={0.5} sx={{ alignItems: 'start' }}>
        <Typography>{contact.name}</Typography>
        <Link href={`mailto:${contact.email}?subject=${encodeURIComponent(subject)}`}>{contact.email}</Link>
        {contact.phone && <Link href={`tel:${contact.phone.replace(/[^+\d]/g, '')}`}>{contact.phone}</Link>}
        {contact.other && <Typography>{contact.other}</Typography>}
      </Stack>
    </Paper>
  );
}
