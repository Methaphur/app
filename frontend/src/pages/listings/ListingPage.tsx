import Alert from '@mui/material/Alert';
import Skeleton from '@mui/material/Skeleton';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import { formatDay, formatPrice, type Listing } from '../../api/posts';
import BackLink from '../../components/BackLink';
import LoadError from '../../components/LoadError';
import PostView from '../../components/posts/PostView';
import { usePost } from '../../components/posts/usePosts';
import Offers from './Offers';

export default function ListingPage() {
  const { post: listing, error, refetch } = usePost('listings');
  return (
    <Stack spacing={2.5}>
      <BackLink to="/listings">Listings</BackLink>
      {error && <LoadError message={error} onRetry={refetch} />}
      {!listing && !error && <Skeleton variant="rounded" height={320} />}
      {listing && (
        <PostView
          section="listings"
          post={listing}
          title={listing.title}
          subject={listing.title}
          facts={{
            Condition: listing.condition,
            Where: listing.location,
            Category: listing.category,
            Posted: formatDay(listing.created),
          }}
          contactTitle="Contact the seller"
          finished={listing.sold}
          finishedField="sold"
          more={<><SaleNote listing={listing} /><Offers listing={listing} /></>}
        >
          <Typography color="primary" sx={{ fontSize: '1.375rem', fontWeight: 700 }}>{formatPrice(listing.price)}</Typography>
        </PostView>
      )}
    </Stack>
  );
}

function SaleNote({ listing: { sale } }: { listing: Listing }) {
  if (!sale) return null;
  const price = `₹${sale.price.toLocaleString('en-IN')}`;
  return (
    <Alert severity="success" sx={{ overflowWrap: 'anywhere' }}>
      {sale.yours
        ? `It's yours, for ${price}. Contact the seller to pay and collect it.`
        : `Sold to ${sale.buyer.name} (${sale.buyer.email}) for ${price}.`}
    </Alert>
  );
}
