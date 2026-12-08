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
import { useEffect, useState } from 'react';
import { ApiError } from '../../api/client';
import { formatRupees, type Listing } from '../../api/posts';
import { formatTimeLeft, getBids, makeBid, type Auction, type Bid } from '../../api/trading';
import ConfirmDialog from '../../components/ConfirmDialog';
import Form from '../../components/Form';
import LoadError from '../../components/LoadError';
import LoginButton from '../../components/LoginButton';
import { LIVE_MS, useRefreshPosts } from '../../components/posts/usePosts';
import RupeeField from '../../components/RupeeField';
import { useAuthStore } from '../../datastore/authStore';
import AuctionControls from './AuctionControls';

interface Props {
  listing: Listing;
  auction: Auction;
}

/** How an auction is going, and everything people can do in it. */
export default function AuctionPanel({ listing, auction }: Props) {
  const userId = useAuthStore((state) => state.session?.user.id);
  const { data: bids, error, refetch } = useQuery({
    queryKey: ['posts', 'listings', 'bids', userId, listing.id],
    queryFn: () => getBids(listing.id),
    refetchInterval: auction.closed ? false : LIVE_MS,
  });

  return (
    <Paper variant="outlined" component="section" sx={{ p: 2 }}>
      <Stack spacing={2}>
        <div>
          <Typography variant="h2" gutterBottom>Auction</Typography>
          <Typography color="text.secondary">{auction.highest === null ? 'Starting price' : 'Highest bid'}</Typography>
          <Typography color="primary" sx={{ fontSize: '1.375rem', fontWeight: 700 }}>
            {formatRupees(auction.highest ?? listing.price)}
          </Typography>
          <TimeLeft auction={auction} />
        </div>
        {auction.closed && !listing.sold && <Alert severity="info">It ended without being sold.</Alert>}
        {auction.closed && listing.sold && !listing.mine && !listing.sale && bids?.some(({ mine }) => mine) && (
          <Alert severity="info">Someone else got it.</Alert>
        )}
        {!auction.closed && !listing.mine && (userId === undefined
          ? <LoginButton>Log in to bid</LoginButton>
          : <BidForm listing={listing} auction={auction} />)}
        {!bids && error && <LoadError message={error.message} onRetry={refetch} />}
        {bids && <Bids listing={listing} bids={bids} />}
        {listing.mine && <AuctionControls listing={listing} auction={auction} highest={bids?.[0]} />}
      </Stack>
    </Paper>
  );
}

const formatTime = (time: string) =>
  new Date(time).toLocaleString('en-IN', { day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit' });

function TimeLeft({ auction }: { auction: Auction }) {
  const [now, setNow] = useState(Date.now);
  useEffect(() => {
    if (auction.closed) return;
    const timer = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(timer);
  }, [auction.closed]);

  if (auction.closed) return <Typography>Ended {formatTime(auction.closed)}</Typography>;
  const left = Date.parse(auction.ends) - now;
  return (
    <Typography>
      {left > 0 ? <><strong>{formatTimeLeft(left)}</strong> left, until {formatTime(auction.ends)}</> : 'Ending now…'}
    </Typography>
  );
}

function BidForm({ listing, auction }: Props) {
  const refresh = useRefreshPosts('listings');
  const [amount, setAmount] = useState('');
  const [buying, setBuying] = useState(false);
  const bid = useMutation({
    mutationFn: (rupees: string) => makeBid(listing.id, rupees),
    onSuccess: () => {
      setAmount('');
      setBuying(false);
    },
    // Even if it failed, since that can be because someone else has bid.
    onSettled: refresh,
  });

  const { buyout } = auction;
  const submit = () => {
    if (buyout !== null && Number(amount) >= buyout) startBuying();
    else bid.mutate(amount);
  };
  const startBuying = () => {
    bid.reset();
    setBuying(true);
  };
  const amountError = bid.error instanceof ApiError ? bid.error.fields.amount : undefined;

  return (
    <Stack spacing={1.5}>
      {auction.winning
        ? <Alert severity="success">You have the highest bid.</Alert>
        : (
          <Form onSubmit={submit} busy={bid.isPending} error={buying ? undefined : bid.error?.message} submitLabel="Bid">
            <RupeeField
              label="Your bid"
              helperText={`At least ${formatRupees(auction.next)}. You can't take a bid back, and the seller will see your name and email.`}
              value={amount}
              onChange={setAmount}
              error={amountError}
            />
          </Form>
        )}
      {buyout !== null && (
        <>
          <Button variant="outlined" size="large" onClick={startBuying}>Buy now for {formatRupees(buyout)}</Button>
          <ConfirmDialog
            open={buying}
            title={`Buy this for ${formatRupees(buyout)}?`}
            confirmLabel="Buy"
            busy={bid.isPending}
            error={bid.error?.message}
            onConfirm={() => bid.mutate(String(buyout))}
            onClose={() => setBuying(false)}
          >
            <Typography>This ends the auction, and you can't undo it. You then arrange with the seller how to pay and collect it.</Typography>
          </ConfirmDialog>
        </>
      )}
    </Stack>
  );
}

function Bids({ listing, bids }: { listing: Listing; bids: Bid[] }) {
  if (bids.length === 0) return <Typography color="text.secondary">No bids{listing.auction?.closed ? '.' : ' yet.'}</Typography>;
  return (
    <div>
      <Typography component="h3" sx={{ fontWeight: 700 }}>{bids.length === 1 ? '1 bid' : `${bids.length} bids`}</Typography>
      <List disablePadding sx={{ maxHeight: 320, overflow: 'auto' }}>
        {bids.map((bid, index) => (
          <ListItem key={bid.id} disableGutters divider={index < bids.length - 1}>
            <ListItemText
              primary={<><strong>{formatRupees(bid.amount)}</strong>{bid.mine && ' (yours)'}</>}
              secondary={
                <>
                  {[bid.by?.name, formatTime(bid.created)].filter(Boolean).join(', ')}
                  {bid.by && (
                    <>
                      <br />
                      <Link href={`mailto:${bid.by.email}?subject=${encodeURIComponent(listing.title)}`}>{bid.by.email}</Link>
                    </>
                  )}
                </>
              }
              sx={{ overflowWrap: 'anywhere' }}
            />
          </ListItem>
        ))}
      </List>
    </div>
  );
}
