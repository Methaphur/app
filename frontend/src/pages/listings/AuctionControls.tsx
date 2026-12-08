import Button from '@mui/material/Button';
import Dialog from '@mui/material/Dialog';
import DialogActions from '@mui/material/DialogActions';
import DialogContent from '@mui/material/DialogContent';
import DialogTitle from '@mui/material/DialogTitle';
import FormControlLabel from '@mui/material/FormControlLabel';
import Radio from '@mui/material/Radio';
import RadioGroup from '@mui/material/RadioGroup';
import Typography from '@mui/material/Typography';
import { useState } from 'react';
import { formatRupees, type Listing } from '../../api/posts';
import { closeAuction, reopenAuction, toMinutes, type Auction, type Bid, type ReopenBids } from '../../api/trading';
import Form from '../../components/Form';
import { useRefreshPosts } from '../../components/posts/usePosts';
import { useForm } from '../../components/useForm';
import DurationField from './DurationField';

interface Props {
  listing: Listing;
  auction: Auction;
  highest?: Bid;
}

/** For the seller. */
export default function AuctionControls(props: Props) {
  const [open, setOpen] = useState(false);
  const { closed } = props.auction;
  const label = closed ? 'Re-open the auction' : 'Close the auction';
  const ActionForm = closed ? ReopenForm : CloseForm;
  return (
    <>
      <Button variant="outlined" onClick={() => setOpen(true)} sx={{ alignSelf: 'start' }}>{label}</Button>
      <Dialog open={open} onClose={() => setOpen(false)} fullWidth maxWidth="xs">
        <DialogTitle>{label}</DialogTitle>
        {/* The room above is for the label of the first field. */}
        <DialogContent sx={{ pt: '8px !important' }}>
          <ActionForm {...props} onDone={() => setOpen(false)} />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setOpen(false)}>Cancel</Button>
        </DialogActions>
      </Dialog>
    </>
  );
}

type FormProps = Props & { onDone: () => void };

function Choice({ value, label }: { value: string; label: string }) {
  return <FormControlLabel value={value} label={label} control={<Radio />} sx={{ overflowWrap: 'anywhere' }} />;
}

function CloseForm({ listing, highest, onDone }: FormProps) {
  const refresh = useRefreshPosts('listings');
  const [sell, setSell] = useState(true);
  const form = useForm(async () => {
    await closeAuction(listing.id, sell);
    // Before the page changes, or the dialog would turn into the one for re-opening.
    onDone();
    await refresh();
  }, () => {});
  return (
    <Form onSubmit={form.submit} busy={form.busy} error={form.error} submitLabel="Close it">
      {highest ? (
        <RadioGroup aria-label="What happens to it?" value={sell ? 'sell' : 'keep'} onChange={(_, value) => setSell(value === 'sell')}>
          <Choice value="sell" label={`Sell it to ${highest.by?.name ?? 'the highest bidder'} for ${formatRupees(highest.amount)}`} />
          <Choice value="keep" label="Don't sell it" />
        </RadioGroup>
      ) : <Typography>Nobody has bid, so it won't be sold.</Typography>}
    </Form>
  );
}

function ReopenForm({ listing, auction, highest, onDone }: FormProps) {
  const refresh = useRefreshPosts('listings');
  const boughtOut = auction.buyout !== null && auction.highest !== null && auction.highest >= auction.buyout;
  const [amount, setAmount] = useState('1');
  const [unit, setUnit] = useState('days');
  const [bids, setBids] = useState<ReopenBids>(boughtOut ? 'drop_highest' : 'keep');
  const form = useForm(async () => {
    await reopenAuction(listing.id, toMinutes({ amount, unit }), bids);
    onDone();
    await refresh();
  }, () => {});
  return (
    <Form onSubmit={form.submit} busy={form.busy} error={form.fields.bids ?? form.error} submitLabel="Re-open it">
      <DurationField
        amount={{ value: amount, onChange: setAmount }}
        unit={{ value: unit, onChange: setUnit }}
        error={form.fields.minutes}
      />
      {highest && (
        <RadioGroup aria-label="What happens to the bids?" value={bids} onChange={(_, value) => setBids(value as ReopenBids)}>
          {!boughtOut && <Choice value="keep" label="Keep all the bids" />}
          <Choice value="drop_highest" label={`Remove the bids of ${highest.by?.name ?? 'the highest bidder'}`} />
          <Choice value="clear" label="Remove every bid and start over" />
        </RadioGroup>
      )}
    </Form>
  );
}
