import Box from '@mui/material/Box';
import Button from '@mui/material/Button';
import Card from '@mui/material/Card';
import CardActionArea from '@mui/material/CardActionArea';
import CardContent from '@mui/material/CardContent';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import { Link } from 'react-router-dom';
import { serverUrl } from '../../api/client';
import { formatPrice, formatRupees, type Listing } from '../../api/posts';
import { formatTimeLeft } from '../../api/trading';
import PostFilters, { FilterChip } from '../../components/posts/PostFilters';
import PostResults from '../../components/posts/PostResults';
import { useFilters, usePosts } from '../../components/posts/usePosts';
import { useListingChoices } from './useListingChoices';

export default function ListingsPage() {
  const [filters, change] = useFilters(['q', 'category', 'mine', 'auction']);
  const query = usePosts('listings', filters);
  const { data: choices } = useListingChoices();

  return (
    <Stack spacing={2.5}>
      <Stack direction="row" sx={{ justifyContent: 'space-between', alignItems: 'start', gap: 2 }}>
        <div>
          <Typography variant="h1">Listings</Typography>
          <Typography color="text.secondary">Buy and sell things on campus</Typography>
        </div>
        <Button variant="contained" component={Link} to="/listings/new">Sell</Button>
      </Stack>

      <PostFilters filters={filters} onChange={change} categories={choices?.categories ?? []}>
        <FilterChip
          label="Auctions"
          selected={Boolean(filters.auction)}
          onClick={() => change({ auction: filters.auction ? '' : '1' })}
        />
      </PostFilters>

      <PostResults query={query} filtered={Object.values(filters).some(Boolean)}>
        {(listings) => (
          <Box sx={{ display: 'grid', gap: 1.5, gridTemplateColumns: 'repeat(2, minmax(0, 1fr))' }}>
            {listings.map((listing) => <ListingCard key={listing.id} listing={listing} />)}
          </Box>
        )}
      </PostResults>
    </Stack>
  );
}

function ListingCard({ listing }: { listing: Listing }) {
  const { auction } = listing;
  const status = listing.hidden ? 'Hidden' : listing.sold ? 'Sold' : auction?.closed ? 'Ended' : '';
  const price = auction ? formatRupees(auction.highest ?? listing.price) : formatPrice(listing.price);
  return (
    <Card variant="outlined">
      <CardActionArea
        component={Link}
        to={`/listings/${listing.id}`}
        sx={{ height: '100%', display: 'flex', flexDirection: 'column', alignItems: 'stretch', justifyContent: 'start' }}
      >
        <Box
          component="img"
          src={listing.photo ? serverUrl(listing.photo) : undefined}
          alt=""
          loading="lazy"
          sx={{ display: 'block', width: '100%', aspectRatio: '1', objectFit: 'cover', bgcolor: 'action.hover' }}
        />
        <CardContent sx={{ p: 1.5 }}>
          <Typography sx={{ fontWeight: 700 }}>
            {[price, status].filter(Boolean).join(' · ')}
          </Typography>
          <Typography
            sx={{
              display: '-webkit-box', WebkitBoxOrient: 'vertical', WebkitLineClamp: 2, overflow: 'hidden', overflowWrap: 'anywhere',
            }}
          >
            {listing.title}
          </Typography>
          {auction && !auction.closed && (
            <Typography variant="body2" color="primary" sx={{ fontWeight: 600 }}>
              Auction, {formatTimeLeft(Date.parse(auction.ends) - Date.now())} left
            </Typography>
          )}
          {auction?.closed && <Typography variant="body2" color="text.secondary">Auction over</Typography>}
          <Typography variant="body2" color="text.secondary">{listing.condition}</Typography>
        </CardContent>
      </CardActionArea>
    </Card>
  );
}
