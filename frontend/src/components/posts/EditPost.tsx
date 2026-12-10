import Skeleton from '@mui/material/Skeleton';
import { Navigate } from 'react-router-dom';
import type { ComponentType } from 'react';
import type { Section, Sections } from '../../api/posts';
import LoadError from '../LoadError';
import { usePost } from './usePosts';

/** Loads the post in the page's address, then shows a form for it. */
export default function EditPost<S extends Section>({ section, form: Form }: { section: S; form: ComponentType<{ post: Sections[S] }> }) {
  const { id, post, error, refetch } = usePost(section);
  if (error) return <LoadError message={error} onRetry={refetch} />;
  if (!post) return <Skeleton variant="rounded" height={320} />;
  if (!post.mine) return <Navigate to={`/${section}/${id}`} replace />;
  return <Form post={post} />;
}
