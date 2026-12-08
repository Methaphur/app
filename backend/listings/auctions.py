"""
How auctions work. Whatever calls these, except settle(), must be in a
transaction and have locked the listing, as TradeView does.

Nothing runs in the background to close auctions on time. Instead, every request
that could show one calls settle() first.
"""

from datetime import timedelta

from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from notifications import events

from .models import Auction, Bid, Listing

MIN_MINUTES = 10
MAX_MINUTES = 30 * 24 * 60

# How long closed ones stay in the list, so that everyone who bid can see what happened.
LISTED_FOR = timedelta(days=2)

# When to tell people that one is about to end. Not if it's hardly started.
WARNING = timedelta(hours=1)


def warned_already(minutes):
    return timedelta(minutes=minutes) < 2 * WARNING


def next_bid(price, increment, buyout, highest):
    """The least that someone can bid."""
    least = price if highest is None else highest + increment
    return least if buyout is None else min(least, buyout)


def highest_bid(auction):
    return auction.bids.select_related('by__user').order_by('-amount').first()


def start(listing, minutes, **details):
    return Auction.objects.create(
        listing=listing, ends=timezone.now() + timedelta(minutes=minutes), warned=warned_already(minutes), **details,
    )


def bid(auction, profile, amount):
    """Bidding the buy-out price, or more, wins at that price."""
    now = timezone.now()
    if auction.closed or auction.ends <= now:
        raise ValidationError({'detail': 'This auction is over.'})
    buying_out = auction.buyout is not None and amount >= auction.buyout
    highest = highest_bid(auction)
    if buying_out:
        amount = auction.buyout
    else:
        if highest and highest.by == profile:
            raise ValidationError({'detail': 'You already have the highest bid.'})
        least = next_bid(auction.listing.price, auction.increment, auction.buyout, highest and highest.amount)
        if amount < least:
            raise ValidationError({'amount': f'Bid at least ₹{least}.'})
    made = Bid.objects.create(auction=auction, by=profile, amount=amount)
    if buying_out:
        close(auction, now)
    else:
        events.bid_made(auction, made, highest)


def close(auction, when, sell=True, by_seller=False):
    """The highest bidder gets it, unless it isn't to be sold."""
    highest = highest_bid(auction) if sell else None
    auction.closed = when
    auction.save(update_fields=['closed'])
    if highest:
        listing = auction.listing
        listing.sold, listing.buyer, listing.sold_price = True, highest.by, highest.amount
        listing.save(update_fields=['sold', 'buyer', 'sold_price'])
    events.auction_closed(auction, highest, by_seller)


KEEP, DROP_HIGHEST, CLEAR = 'keep', 'drop_highest', 'clear'


def reopen(auction, minutes, bids):
    """For a closed one. `bids` says what becomes of those already made."""
    highest = highest_bid(auction)
    before = events.bidders(auction.listing)
    if bids == CLEAR:
        auction.bids.all().delete()
    elif bids == DROP_HIGHEST and highest:
        # All of theirs, or they might still win with a lower one.
        auction.bids.filter(by=highest.by).delete()
    elif highest and auction.buyout is not None and highest.amount >= auction.buyout:
        raise ValidationError({'bids': 'Someone bid the buy-out price, so that bid has to go.'})
    listing = auction.listing
    listing.sold, listing.buyer, listing.sold_price = False, None, None
    listing.save(update_fields=['sold', 'buyer', 'sold_price'])
    auction.ends, auction.closed = timezone.now() + timedelta(minutes=minutes), None
    auction.warned = warned_already(minutes)
    auction.save(update_fields=['ends', 'closed', 'warned'])
    events.auction_reopened(auction, before - events.bidders(listing))


def settle():
    """Close the auctions whose time is up, and tell people about those that end soon."""
    now = timezone.now()
    due = Auction.objects.filter(
        Q(ends__lte=now) | Q(ends__lte=now + WARNING, warned=False), closed=None, ends__lte=now + WARNING,
    )
    for pk in due.values_list('listing_id', flat=True):
        with transaction.atomic():
            # Someone else's request may be doing the same.
            if not Listing.objects.select_for_update(skip_locked=True).filter(pk=pk).order_by('pk').first():
                continue
            auction = due.filter(listing=pk).select_related('listing__op').first()
            if auction is None:
                continue
            if auction.ends <= now:
                # Not now, which is only when someone happened to look.
                close(auction, auction.ends)
            else:
                auction.warned = True
                auction.save(update_fields=['warned'])
                events.auction_ending(auction, highest_bid(auction))
