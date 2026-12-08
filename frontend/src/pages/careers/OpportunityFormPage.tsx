import MenuItem from '@mui/material/MenuItem';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import { dateLabel, OPPORTUNITY_CATEGORIES, todayForInput, type Opportunity } from '../../api/posts';
import BackLink from '../../components/BackLink';
import { Field } from '../../components/Fields';
import Form from '../../components/Form';
import ContactFields from '../../components/posts/ContactFields';
import PhotoField from '../../components/posts/PhotoField';
import { usePostForm } from '../../components/posts/usePostForm';

export default function OpportunityFormPage({ post }: { post?: Opportunity }) {
  const { values, field, photoField, formProps } = usePostForm({
    section: 'careers',
    post,
    photoRequired: false,
    initial: {
      category: post?.category ?? '',
      title: post?.title ?? '',
      organisation: post?.organisation ?? '',
      deadline: post?.deadline ?? '',
      link: post?.link ?? '',
      description: post?.description ?? '',
      phone: post?.contact?.phone ?? '',
      other_contact: post?.contact?.other ?? '',
    },
  });
  // One that has passed can stay, so that the rest can still be edited.
  const today = todayForInput();
  const earliest = post?.deadline && post.deadline < today ? post.deadline : today;

  return (
    <Stack spacing={2.5}>
      <BackLink to={post ? `/careers/${post.id}` : '/careers'}>{post ? 'Your post' : 'Careers'}</BackLink>
      <Typography variant="h1">{post ? 'Edit your post' : 'Post in Careers'}</Typography>
      <Form {...formProps}>
        <Field label="Category" select {...field('category')}>
          {OPPORTUNITY_CATEGORIES.map((name) => <MenuItem key={name} value={name}>{name}</MenuItem>)}
        </Field>
        <Field
          label="Title"
          placeholder="Summer research programme 2027"
          slotProps={{ htmlInput: { maxLength: 200 } }}
          {...field('title')}
        />
        <Field
          label="Where is it?"
          placeholder="TIFR, Mumbai"
          slotProps={{ htmlInput: { maxLength: 200 } }}
          {...field('organisation')}
        />
        <Field
          label={`${dateLabel(values.category)} (optional)`}
          type="date"
          required={false}
          helperText="If there are several, give the next one. When you change it, everyone who saved this is told."
          slotProps={{ htmlInput: { min: earliest }, inputLabel: { shrink: true } }}
          {...field('deadline')}
        />
        <Field
          label="Website (optional)"
          required={false}
          slotProps={{ htmlInput: { maxLength: 500, inputMode: 'url', autoCapitalize: 'none' } }}
          {...field('link')}
        />
        <Field
          label="Describe it"
          placeholder="Who can apply, how to, and what it pays or costs"
          multiline
          minRows={4}
          slotProps={{ htmlInput: { maxLength: 5000 } }}
          {...field('description')}
        />
        <PhotoField {...photoField} />
        <ContactFields phone={field('phone')} other={field('other_contact')} />
      </Form>
    </Stack>
  );
}
