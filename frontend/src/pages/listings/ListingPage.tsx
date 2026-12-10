import Alert from '@mui/material/Alert';
import Skeleton from '@mui/material/Skeleton';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import { formatDay, formatPrice, formatRupees, type Listing } from '../../api/posts';
import BackLink from '../../components/BackLink';
import LoadError from '../../components/LoadError';
import PostView from '../../components/posts/PostView';
import { usePost } from '../../components/posts/usePosts';
import AuctionPanel from './AuctionPanel';
import FollowButton from './FollowButton';
import Offers from './Offers';

const isOpenAuction = ({ auction }: Listing) => auction !== null && !auction.closed;

export default function ListingPage() {
  const { post: listing, error, refetch } = usePost('listings', isOpenAuction);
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
          canFinish={!listing.auction}
          more={(
            <>
              <FollowButton listing={listing} />
              <SaleNote listing={listing} />
              {listing.auction
                ? <AuctionPanel listing={listing} auction={listing.auction} />
                : <Offers listing={listing} />}
            </>
          )}
        >
          {!listing.auction && (
            <Typography color="primary" sx={{ fontSize: '1.375rem', fontWeight: 700 }}>{formatPrice(listing.price)}</Typography>
          )}
        </PostView>
      )}
    </Stack>
  );
}

function SaleNote({ listing: { sale } }: { listing: Listing }) {
  if (!sale) return null;
  const price = formatRupees(sale.price);
  return (
    <Alert severity="success" sx={{ overflowWrap: 'anywhere' }}>
      {sale.yours
        ? `It's yours, for ${price}. Contact the seller to pay and collect it.`
        : `Sold to ${sale.buyer.name} (${sale.buyer.email}) for ${price}.`}
    </Alert>
  );
}
