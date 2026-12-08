import MenuItem from '@mui/material/MenuItem';
import Stack from '@mui/material/Stack';
import ToggleButton from '@mui/material/ToggleButton';
import ToggleButtonGroup from '@mui/material/ToggleButtonGroup';
import Typography from '@mui/material/Typography';
import { LOST_CATEGORIES, todayForInput, type LostItem } from '../../api/posts';
import BackLink from '../../components/BackLink';
import { Field } from '../../components/Fields';
import Form from '../../components/Form';
import ContactFields from '../../components/posts/ContactFields';
import PhotoField from '../../components/posts/PhotoField';
import { usePostForm } from '../../components/posts/usePostForm';

export default function LnfFormPage({ post }: { post?: LostItem }) {
  const { field, photoField, formProps } = usePostForm({
    section: 'lnf',
    post,
    photoRequired: false,
    initial: {
      kind: post?.kind ?? 'Lost',
      category: post?.category ?? '',
      location: post?.location ?? '',
      date: post?.date ?? todayForInput(),
      description: post?.description ?? '',
      phone: post?.contact?.phone ?? '',
      other_contact: post?.contact?.other ?? '',
    },
  });
  const kind = field('kind');
  const lost = kind.value === 'Lost';

  return (
    <Stack spacing={2.5}>
      <BackLink to={post ? `/lnf/${post.id}` : '/lnf'}>{post ? 'Your post' : 'Lost & Found'}</BackLink>
      <Typography variant="h1">{post ? 'Edit your post' : 'Post in Lost & Found'}</Typography>
      <Form {...formProps}>
        <ToggleButtonGroup
          exclusive
          fullWidth
          color="primary"
          aria-label="Did you lose it or find it?"
          value={kind.value}
          onChange={(_, value: string | null) => value && kind.onChange(value)}
        >
          <ToggleButton value="Lost">I lost something</ToggleButton>
          <ToggleButton value="Found">I found something</ToggleButton>
        </ToggleButtonGroup>
        <Field select label="What is it?" {...field('category')}>
          {LOST_CATEGORIES.map((name) => <MenuItem key={name} value={name}>{name}</MenuItem>)}
        </Field>
        <Field
          label={lost ? 'Where did you lose it?' : 'Where did you find it?'}
          slotProps={{ htmlInput: { maxLength: 200 } }}
          {...field('location')}
        />
        <Field
          label="When?"
          type="date"
          slotProps={{ htmlInput: { max: todayForInput() }, inputLabel: { shrink: true } }}
          {...field('date')}
        />
        <Field
          label="Describe it"
          multiline
          minRows={3}
          helperText={lost ? undefined : 'Leave out something only its owner would know, so you can check'}
          slotProps={{ htmlInput: { maxLength: 2000 } }}
          {...field('description')}
        />
        <PhotoField {...photoField} />
        <ContactFields phone={field('phone')} other={field('other_contact')} />
      </Form>
    </Stack>
  );
}
