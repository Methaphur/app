import InputAdornment from '@mui/material/InputAdornment';
import MenuItem from '@mui/material/MenuItem';
import Skeleton from '@mui/material/Skeleton';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import type { Listing } from '../../api/posts';
import BackLink from '../../components/BackLink';
import { Field } from '../../components/Fields';
import Form from '../../components/Form';
import LoadError from '../../components/LoadError';
import PhotoField from '../../components/posts/PhotoField';
import { usePostForm } from '../../components/posts/usePostForm';
import { useListingChoices } from './useListingChoices';

export default function ListingFormPage({ post }: { post?: Listing }) {
  const { data: choices, error, refetch } = useListingChoices();
  const { field, photoField, formProps } = usePostForm({
    section: 'listings',
    post,
    photoRequired: true,
    initial: {
      title: post?.title ?? '',
      price: post ? String(post.price) : '',
      category: post?.category ?? '',
      condition: post?.condition ?? '',
      location: post?.location ?? '',
      description: post?.description ?? '',
    },
  });

  return (
    <Stack spacing={2.5}>
      <BackLink to={post ? `/listings/${post.id}` : '/listings'}>{post ? 'Your listing' : 'Listings'}</BackLink>
      <Typography variant="h1">{post ? 'Edit your listing' : 'Sell something'}</Typography>
      {!choices && (error ? <LoadError message={error.message} onRetry={refetch} /> : <Skeleton variant="rounded" height={320} />)}
      {choices && (
        <Form {...formProps}>
          <PhotoField {...photoField} />
          <Field label="What is it?" slotProps={{ htmlInput: { maxLength: 200 } }} {...field('title')} />
          <Field
            label="Price"
            helperText="0 if you're giving it away"
            slotProps={{
              htmlInput: { inputMode: 'numeric', pattern: '[0-9]{1,7}', title: 'A whole number of rupees' },
              input: { startAdornment: <InputAdornment position="start">₹</InputAdornment> },
            }}
            {...field('price')}
          />
          <Field select label="Category" {...field('category')}>
            {choices.categories.map((name) => <MenuItem key={name} value={name}>{name}</MenuItem>)}
          </Field>
          <Field select label="Condition" {...field('condition')}>
            {choices.conditions.map((name) => <MenuItem key={name} value={name}>{name}</MenuItem>)}
          </Field>
          <Field select label="Where is it?" {...field('location')}>
            {choices.locations.map((name) => <MenuItem key={name} value={name}>{name}</MenuItem>)}
          </Field>
          <Field
            label="Describe it"
            multiline
            minRows={3}
            slotProps={{ htmlInput: { maxLength: 2000 } }}
            {...field('description')}
          />
          <Typography variant="body2" color="text.secondary">
            Anyone using the app will see your name and email, even without logging in.
          </Typography>
        </Form>
      )}
    </Stack>
  );
}
