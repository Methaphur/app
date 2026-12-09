import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useGoBack } from '../../navigation/navStore';
import { ApiError } from '../../api/client';
import { addPost, changePost, type Details, type Post, type Section } from '../../api/posts';
import { useForm } from '../useForm';
import type { Photo } from './PhotoField';
import { useRefreshPosts } from './usePosts';

interface Options<T> {
  section: Section;
  /** The post being edited, if it isn't a new one. */
  post?: Post;
  initial: T;
  photoRequired: boolean;
  /** What to send, if it isn't just the values. */
  prepare?: (values: T) => Details;
}

/** The state of a form for adding or editing a post. */
export function usePostForm<T extends Record<string, string>>({ section, post, initial, photoRequired, prepare }: Options<T>) {
  const navigate = useNavigate();
  const goBack = useGoBack();
  const refresh = useRefreshPosts(section);
  const [values, setValues] = useState(initial);
  const [photo, setPhoto] = useState<Photo>(post?.photo ?? null);

  const form = useForm(
    async () => {
      if (photoRequired && !photo) throw new ApiError(400, 'Add a photo first.', { photo: 'Add a photo.' });
      // A path is the photo that's there already, so there's nothing to send.
      const prepared = prepare ? prepare(values) : values;
      const details = typeof photo === 'string' ? prepared : { ...prepared, photo };
      const saved = await (post ? changePost(section, post.id, details) : addPost(section, details));
      // Wait, so that the old version isn't what people see next.
      await refresh();
      // An edit goes back to the post, so that it isn't in the history twice.
      if (post) goBack(`/${section}/${saved.id}`);
      else navigate(`/${section}/${saved.id}`, { replace: true });
    },
    () => {},
  );

  return {
    values,
    errors: form.fields,
    /** What a Field needs to edit one of the values. */
    field: (name: keyof T & string) => ({
      value: values[name],
      onChange: (value: string) => setValues({ ...values, [name]: value }),
      error: form.fields[name],
    }),
    photoField: { value: photo, onChange: setPhoto, error: form.fields.photo, optional: !photoRequired },
    formProps: { onSubmit: form.submit, busy: form.busy, error: form.error, submitLabel: post ? 'Save' : 'Post' },
  };
}
