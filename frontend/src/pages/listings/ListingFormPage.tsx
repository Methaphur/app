import MenuItem from '@mui/material/MenuItem';
import Skeleton from '@mui/material/Skeleton';
import Stack from '@mui/material/Stack';
import ToggleButton from '@mui/material/ToggleButton';
import ToggleButtonGroup from '@mui/material/ToggleButtonGroup';
import Typography from '@mui/material/Typography';
import type { Listing } from '../../api/posts';
import { toMinutes } from '../../api/trading';
import BackLink from '../../components/BackLink';
import { Field } from '../../components/Fields';
import Form from '../../components/Form';
import LoadError from '../../components/LoadError';
import ContactFields from '../../components/posts/ContactFields';
import PhotoField from '../../components/posts/PhotoField';
import { usePostForm } from '../../components/posts/usePostForm';
import RupeeField from '../../components/RupeeField';
import DurationField from './DurationField';
import { useListingChoices } from './useListingChoices';

export default function ListingFormPage({ post }: { post?: Listing }) {
  const { data: choices, error, refetch } = useListingChoices();
  const auction = post?.auction;
  // Once someone has bid, the prices stay as they are.
  const pricesFixed = Boolean(auction && (auction.closed || auction.bids > 0));
  const { values, errors, field, photoField, formProps } = usePostForm({
    section: 'listings',
    post,
    photoRequired: true,
    initial: {
      title: post?.title ?? '',
      selling: auction ? 'auction' : 'sale',
      price: post ? String(post.price) : '',
      increment: auction ? String(auction.increment) : '',
      buyout: auction?.buyout ? String(auction.buyout) : '',
      amount: '3',
      unit: 'days',
      category: post?.category ?? '',
      condition: post?.condition ?? '',
      location: post?.location ?? '',
      description: post?.description ?? '',
      phone: post?.contact?.phone ?? '',
      other_contact: post?.contact?.other ?? '',
    },
    prepare: ({ selling, price, increment, buyout, amount, unit, ...rest }) => ({
      ...rest,
      ...(!pricesFixed && { price }),
      ...(selling === 'auction' && !pricesFixed && { increment, buyout }),
      ...(selling === 'auction' && !post && { minutes: toMinutes({ amount, unit }) }),
    }),
  });

  const isAuction = values.selling === 'auction';

  return (
    <Stack spacing={2.5}>
      <BackLink to={post ? `/listings/${post.id}` : '/listings'}>{post ? 'Your listing' : 'Listings'}</BackLink>
      <Typography variant="h1">{post ? 'Edit your listing' : 'Sell something'}</Typography>
      {!choices && (error ? <LoadError message={error.message} onRetry={refetch} /> : <Skeleton variant="rounded" height={320} />)}
      {choices && (
        <Form {...formProps}>
          <PhotoField {...photoField} />
          <Field label="What is it?" slotProps={{ htmlInput: { maxLength: 200 } }} {...field('title')} />
          {!post && (
            <ToggleButtonGroup
              exclusive
              fullWidth
              color="primary"
              aria-label="How are you selling it?"
              value={values.selling}
              onChange={(_, value: string | null) => value && field('selling').onChange(value)}
            >
              <ToggleButton value="sale">Set a price</ToggleButton>
              <ToggleButton value="auction">Auction it</ToggleButton>
            </ToggleButtonGroup>
          )}
          {isAuction ? (
            <>
              <RupeeField
                label="Starting price"
                helperText={pricesFixed ? 'The prices are fixed now' : undefined}
                disabled={pricesFixed}
                {...field('price')}
              />
              <RupeeField
                label="Minimum raise"
                helperText="Each bid must beat the last by at least this"
                disabled={pricesFixed}
                {...field('increment')}
              />
              <RupeeField
                label="Buy-out price (optional)"
                helperText="Anyone who pays this gets it at once"
                required={false}
                disabled={pricesFixed}
                {...field('buyout')}
              />
              {!post && <DurationField amount={field('amount')} unit={field('unit')} error={errors.minutes} />}
            </>
          ) : (
            <RupeeField label="Price" helperText="0 if you're giving it away" {...field('price')} />
          )}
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
          <ContactFields phone={field('phone')} other={field('other_contact')} />
        </Form>
      )}
    </Stack>
  );
}
