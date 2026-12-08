import Alert from '@mui/material/Alert';
import Button from '@mui/material/Button';
import Link from '@mui/material/Link';
import List from '@mui/material/List';
import ListItem from '@mui/material/ListItem';
import ListItemText from '@mui/material/ListItemText';
import Paper from '@mui/material/Paper';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import { useMutation, useQuery } from '@tanstack/react-query';
import { useState } from 'react';
import { formatDay, formatPrice, type Listing } from '../../api/posts';
import { acceptOffer, getOffers, makeOffer, withdrawOffer, type Offer } from '../../api/trading';
import ConfirmDialog from '../../components/ConfirmDialog';
import Form from '../../components/Form';
import LoadError from '../../components/LoadError';
import LoginButton from '../../components/LoginButton';
import { useRefreshPosts } from '../../components/posts/usePosts';
import RupeeField from '../../components/RupeeField';
import { useForm } from '../../components/useForm';
import { useAuthStore } from '../../datastore/authStore';

/** Making an offer or, for the seller, seeing what people have offered. */
export default function Offers({ listing }: { listing: Listing }) {
  const userId = useAuthStore((state) => state.session?.user.id);
  const { data: offers, error, refetch } = useQuery({
    queryKey: ['posts', 'listings', 'offers', userId, listing.id],
    queryFn: () => getOffers(listing.id),
    enabled: userId !== undefined,
  });

  if (listing.sold && !listing.mine) return null;
  return (
    <Paper variant="outlined" component="section" sx={{ p: 2 }}>
      <Typography variant="h2" gutterBottom>{listing.mine ? 'Offers' : 'Make an offer'}</Typography>
      {userId === undefined && <LoginButton>Log in to make an offer</LoginButton>}
      {!offers && error && <LoadError message={error.message} onRetry={refetch} />}
      {offers && (listing.mine
        ? <AllOffers listing={listing} offers={offers} />
        : <YourOffer key={offers[0]?.amount} listing={listing} offer={offers[0]} />)}
    </Paper>
  );
}

function YourOffer({ listing, offer }: { listing: Listing; offer?: Offer }) {
  const refresh = useRefreshPosts('listings');
  const [amount, setAmount] = useState(offer ? String(offer.amount) : '');
  const form = useForm(async () => {
    await makeOffer(listing.id, amount);
    await refresh();
  }, () => {});
  const withdraw = useMutation({ mutationFn: () => withdrawOffer(listing.id), onSuccess: refresh });

  return (
    <Stack spacing={2}>
      {offer
        ? <Alert severity="success">You've offered {rupees(offer.amount)}.</Alert>
        : (
          <Typography variant="body2" color="text.secondary">
            Whatever you'd like to pay. Only the seller will see it, with your name and email.
          </Typography>
        )}
      <Form onSubmit={form.submit} busy={form.busy} error={form.error} submitLabel={offer ? 'Change your offer' : 'Make an offer'}>
        <RupeeField label="Your offer" value={amount} onChange={setAmount} error={form.fields.amount} />
      </Form>
      {withdraw.error && <Alert severity="error">{withdraw.error.message}</Alert>}
      {offer && <Button color="error" disabled={withdraw.isPending} onClick={() => withdraw.mutate()}>Withdraw your offer</Button>}
    </Stack>
  );
}

function AllOffers({ listing, offers }: { listing: Listing; offers: Offer[] }) {
  const refresh = useRefreshPosts('listings');
  const [accepting, setAccepting] = useState<Offer | null>(null);
  const accept = useMutation({
    mutationFn: acceptOffer.bind(null, listing.id),
    onSuccess: () => setAccepting(null),
    // Even if it failed, since that can be because the offer has changed.
    onSettled: refresh,
  });

  if (offers.length === 0) return <Typography color="text.secondary">Nobody has made one yet.</Typography>;
  return (
    <>
      <List disablePadding>
        {offers.map((offer, index) => (
          <ListItem
            key={offer.id}
            disableGutters
            divider={index < offers.length - 1}
            secondaryAction={!listing.sold && <Button onClick={() => setAccepting(offer)}>Accept</Button>}
          >
            <ListItemText
              primary={<strong>{rupees(offer.amount)}</strong>}
              secondary={
                <>
                  {offer.by?.name}, {formatDay(offer.created)}
                  <br />
                  <Link href={`mailto:${offer.by?.email}?subject=${encodeURIComponent(listing.title)}`}>{offer.by?.email}</Link>
                </>
              }
              sx={{ pr: 4, overflowWrap: 'anywhere' }}
            />
          </ListItem>
        ))}
      </List>
      <ConfirmDialog
        open={accepting !== null}
        title={accepting ? `Sell to ${accepting.by?.name} for ${rupees(accepting.amount)}?` : ''}
        confirmLabel="Sell"
        busy={accept.isPending}
        error={accept.error?.message}
        onConfirm={() => accepting && accept.mutate(accepting)}
        onClose={() => {
          setAccepting(null);
          accept.reset();
        }}
      >
        <Typography>It will be marked as sold. You then arrange with them how to pay and hand it over.</Typography>
      </ConfirmDialog>
    </>
  );
}

/** Unlike a price of 0, an offer of 0 isn't "Free". */
const rupees = (amount: number) => (amount === 0 ? '₹0' : formatPrice(amount));
