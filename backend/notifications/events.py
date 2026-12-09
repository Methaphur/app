"""
Things that happen, and who to tell about them. Call these in the same
transaction as the change, so that people only hear about what really happened.

Never put a bidder's name, or an offer's amount, in what anyone but the seller sees.
"""

from datetime import timedelta

from django.contrib.auth import get_user_model
from django.utils import timezone

from clubs.models import Interest

from .models import APP, OFF, PHONE, Follow, Notification, Preferences

KEPT_FOR = timedelta(days=30)


# --- Telling people ---

def rupees(amount):
    """Grouped as India does: ₹2,50,000."""
    head, tail = str(amount)[:-3], str(amount)[-3:]
    while head:
        head, tail = head[:-2], f'{head[-2:]},{tail}'
    return f'₹{tail}'


def send(kind, users, title, body, *, listing=None, item=None, opportunity=None, event=None, wants=lambda preferences: True):
    """`users` are ids. Tells those of them who want to know."""
    users = get_user_model().objects.filter(pk__in=users, is_active=True)
    users = users.select_related('preferences').prefetch_related('preferences__listing_categories')
    notifications = []
    for user in users:
        preferences = getattr(user, 'preferences', None) or Preferences(user=user)
        level = preferences.level(kind)
        if level != OFF and wants(preferences):
            notifications.append(Notification(
                user=user, kind=kind, title=title[:255], body=body[:500],
                listing=listing, item=item, opportunity=opportunity, event=event, alert=level == PHONE,
            ))
    Notification.objects.bulk_create(notifications)
    Notification.objects.filter(created__lt=timezone.now() - KEPT_FOR).delete()


def seller(listing):
    """Them, unless they've muted it."""
    user = listing.op.user_id
    return set() if Follow.objects.filter(listing=listing, user=user, on=False).exists() else {user}


def bidders(listing):
    auction = getattr(listing, 'auction', None)
    return set(auction.bids.values_list('by__user', flat=True)) if auction else set()


def following(listing, others=()):
    """Everyone who wants to hear about a listing, besides the seller. `others` might too."""
    users = {*others, *bidders(listing), *listing.offers.values_list('by__user', flat=True)}
    for user, on in listing.follows.values_list('user', 'on'):
        (users.add if on else users.discard)(user)
    return users - {listing.op.user_id}


# --- New posts ---

def has_any(words, *texts):
    """Whether any of the words, separated by commas, are in the texts. Or if there aren't any."""
    words = [word.strip().casefold() for word in words.split(',') if word.strip()]
    text = '\n'.join(texts).casefold()
    return not words or any(word in text for word in words)


def wanting(kind, poster):
    """Everyone who wants to hear about new posts, except whoever posted it."""
    return Preferences.objects.filter(**{f'levels__{kind}__in': [APP, PHONE]}).exclude(user=poster).values_list('user', flat=True)


def new_listing(listing):
    auction = getattr(listing, 'auction', None)

    def wants(preferences):
        categories = preferences.listing_categories.all()
        return (
            (not categories or listing.category in categories)
            and preferences.listing_selling in (Preferences.ANY, Preferences.AUCTION if auction else Preferences.SALE)
            and (preferences.listing_max_price is None or listing.price <= preferences.listing_max_price)
            and has_any(preferences.listing_words, listing.title, listing.description, listing.category.name)
        )

    price = rupees(listing.price) if listing.price else 'Free'
    if auction:
        price = f'Auction from {rupees(listing.price)}'
    send(
        'new_listing', wanting('new_listing', listing.op.user_id),
        f'New: {listing.title}', f'{price}. {listing.condition}. {listing.location}.', listing=listing, wants=wants,
    )


def new_item(item):
    def wants(preferences):
        return (
            preferences.lnf_kind in (Preferences.ANY, item.kind)
            and has_any(preferences.lnf_words, item.category, item.desc, item.location)
        )

    send(
        'new_lnf', wanting('new_lnf', item.op.user_id),
        f'{item.kind}: {item.category}', f'{item.location}. {item.desc}', item=item, wants=wants,
    )


def new_opportunity(opportunity):
    def wants(preferences):
        categories = preferences.opportunity_categories
        return (
            (not categories or opportunity.category in categories)
            and has_any(
                preferences.opportunity_words, opportunity.category, opportunity.title, opportunity.organisation, opportunity.description,
            )
        )

    deadline = f' {day_of(opportunity)}.' if opportunity.deadline else ''
    send(
        'new_opportunity', wanting('new_opportunity', opportunity.op.user_id),
        f'{opportunity.category}: {opportunity.title}', f'{opportunity.organisation}.{deadline}',
        opportunity=opportunity, wants=wants,
    )


# --- Saved opportunities ---

def day_of(opportunity):
    """Such as "Deadline: 5 Jan 2027"."""
    name = 'Date' if opportunity.category == 'Talk or event' else 'Deadline'
    return f'{name}: {opportunity.deadline:%-d %b %Y}'


def savers(opportunity):
    return opportunity.saves.values_list('user', flat=True)


def deadline_near(opportunity, days):
    when = {0: 'Today', 1: 'Tomorrow'}.get(days, f'In {days} days')
    send(
        'deadline', savers(opportunity), f'{when}: {opportunity.title}',
        f'{opportunity.organisation}. {day_of(opportunity)}.', opportunity=opportunity,
    )


def deadline_changed(opportunity):
    """Not to whoever changed it."""
    send(
        'deadline', savers(opportunity).exclude(user=opportunity.op.user_id), f'New date: {opportunity.title}',
        f'{day_of(opportunity)}.' if opportunity.deadline else 'It no longer has a deadline.', opportunity=opportunity,
    )


def opportunity_closed(opportunity):
    send(
        'deadline', savers(opportunity).exclude(user=opportunity.op.user_id), f'Closed: {opportunity.title}',
        "It's over, or no longer taking applications.", opportunity=opportunity,
    )


# --- Events ---

def when(event):
    """Such as "Fri 12 Dec, 6:00 pm at LH1"."""
    start = timezone.localtime(event.start)
    where = f' at {event.where}' if event.where else ''
    return f"{start:%a %-d %b}, {start:%-I:%M} {start:%p}".replace('AM', 'am').replace('PM', 'pm') + where


def subscribers(club):
    return set(club.subscriptions.values_list('user', flat=True))


def interested(events):
    return set(Interest.objects.filter(event__in=events).values_list('user', flat=True))


def new_event(event, poster):
    """To the club's subscribers, and anyone else who wants to hear of every event. Once for a series."""
    series = event.series
    repeats = f' {series.get_repeat_display()} until {series.until:%-d %b}.' if series else ''
    title, body = f'{event.club.name}: {event.title}', f'{when(event)}.{repeats}'
    told = subscribers(event.club) - {poster}
    send('club_event', told, title, body, event=event)
    send('new_event', set(wanting('new_event', poster)) - told, title, body, event=event)


def event_changed(event, editor, was_cancelled, rest=()):
    """Its time or place changed, or it was cancelled, perhaps with the `rest` of its series."""
    if event.cancelled:
        title, body = f'Cancelled: {event.title}', f'{event.club.name}, {when(event)}.'
    else:
        title = f'Back on: {event.title}' if was_cancelled else f'Changed: {event.title}'
        body = f'{event.club.name}. Now {when(event)}.'
    if rest:
        body += ' The same goes for the rest of the series.'
    users = (subscribers(event.club) | interested([event, *rest])) - {editor}
    send('event_changed', users, title, body, event=event)


def event_soon(event):
    start, today = timezone.localtime(event.start), timezone.localdate()
    day = {today: 'Today', today + timedelta(days=1): 'Tomorrow'}.get(start.date(), f'{start:%a %-d %b}')
    time = f'{start:%-I:%M} {start:%p}'.replace('AM', 'am').replace('PM', 'pm')
    where = f' {event.where}.' if event.where else ''
    send('event_soon', interested([event]), f'{day}, {time}: {event.title}', f'{event.club.name}.{where}', event=event)


# --- Offers ---

def offer_made(listing, offer):
    send(
        'offer', seller(listing), f'{rupees(offer.amount)} for {listing.title}',
        f'{offer.by.user.name} made you an offer.', listing=listing,
    )


def listing_sold(listing):
    """Not an auction. Those have auction_closed."""
    others = following(listing)
    if listing.buyer:
        buyer = listing.buyer.user_id
        # Even if they muted it, since the seller is waiting for them.
        send(
            'offer_news', {buyer}, f"It's yours: {listing.title}",
            f'Your offer of {rupees(listing.sold_price)} was accepted. Contact the seller to pay and collect it.',
            listing=listing,
        )
        others.discard(buyer)
    send('offer_news', others, f'Sold: {listing.title}', 'Someone else got it.', listing=listing)


# --- Auctions ---

def bid_made(auction, bid, previous):
    """`previous` is the bid it beat, if any."""
    listing = auction.listing
    send(
        'bid', seller(listing), f'{rupees(bid.amount)} bid for {listing.title}',
        f'{bid.by.user.name} has the highest bid.', listing=listing,
    )
    bidder = bid.by.user_id
    others = following(listing) - {bidder}
    body = f'The highest bid is now {rupees(bid.amount)}.'
    if previous and previous.by.user_id in others:
        send('rival_bid', {previous.by.user_id}, f"You've been outbid: {listing.title}", body, listing=listing)
        others.discard(previous.by.user_id)
    # They asked to hear about it, so "only when outbid" isn't about them.
    followers = set(listing.follows.filter(on=True).values_list('user', flat=True))
    send(
        'rival_bid', others, f'New bid: {listing.title}', body, listing=listing,
        wants=lambda preferences: preferences.rival_bids == Preferences.EVERY or preferences.user_id in followers,
    )


def auction_closed(auction, winner, by_seller):
    """`winner` is the bid that won, if any."""
    listing = auction.listing
    others = following(listing)
    if winner:
        send(
            'auction_news', {winner.by.user_id}, f'You won: {listing.title}',
            f"It's yours for {rupees(winner.amount)}. Contact the seller to pay and collect it.", listing=listing,
        )
        others.discard(winner.by.user_id)
        send('auction_news', others, f'Sold: {listing.title}', f'Someone else got it, for {rupees(winner.amount)}.', listing=listing)
    else:
        send('auction_news', others, f'Auction over: {listing.title}', "It wasn't sold.", listing=listing)
    if not by_seller:
        outcome = f'Sold to {winner.by.user.name} for {rupees(winner.amount)}.' if winner else 'Nobody bid.'
        send('auction_over', seller(listing), f'Your auction is over: {listing.title}', outcome, listing=listing)


def auction_reopened(auction, removed):
    """`removed` are the people whose bids were removed."""
    listing = auction.listing
    title = f'Open again: {listing.title}'
    users = following(listing, removed)
    send('auction_news', users & removed, title, 'Your bids were removed, but you can bid again.', listing=listing)
    send('auction_news', users - removed, title, 'You can bid until it ends again.', listing=listing)


def auction_ending(auction, highest):
    listing = auction.listing
    ends = timezone.localtime(auction.ends).strftime('%-I:%M %p').lower()
    price = f'The highest bid is {rupees(highest.amount)}.' if highest else 'There are no bids yet.'
    send('ending_soon', following(listing), f'Ending soon: {listing.title}', f'{price} It ends at {ends}.', listing=listing)
