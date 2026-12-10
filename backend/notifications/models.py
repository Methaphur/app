import hashlib
import secrets

from django.conf import settings
from django.db import models
from django.utils import timezone

OFF, APP, PHONE = 'off', 'app', 'phone'

LEVELS = [
    (OFF, 'Off'),
    (APP, 'In the app'),
    (PHONE, 'In the app and as an alert on the phone'),
]

# What there is to be told about, and how people are told unless they say otherwise.
DEFAULT_LEVELS = {
    # Someone posted something.
    'new_listing': OFF,
    'new_lnf': OFF,
    'new_opportunity': OFF,
    'new_event': OFF,
    # About the clubs you've subscribed to, and events you're interested in.
    'club_event': PHONE,
    'event_changed': PHONE,
    'event_soon': PHONE,
    # About what you've saved in Careers.
    'deadline': PHONE,
    # About what you're selling.
    'offer': PHONE,
    'bid': PHONE,
    'auction_over': PHONE,
    # About what you want to buy.
    'rival_bid': PHONE,
    'ending_soon': APP,
    'auction_news': PHONE,
    'offer_news': PHONE,
}

# In the Android app, people can choose a sound and so on for each of these.
CHANNELS = {
    'new_listing': 'listings',
    'new_lnf': 'lnf',
    'new_opportunity': 'careers',
    'deadline': 'careers',
    'new_event': 'events',
    'club_event': 'events',
    'event_changed': 'events',
    'event_soon': 'events',
    'offer': 'selling',
    'bid': 'selling',
    'auction_over': 'selling',
    'rival_bid': 'buying',
    'ending_soon': 'buying',
    'auction_news': 'buying',
    'offer_news': 'buying',
}


class Preferences(models.Model):
    """What someone wants to be told. People without one get the defaults."""

    EVERY, OUTBID = 'every', 'outbid'
    ANY, SALE, AUCTION = 'any', 'sale', 'auction'
    LOST, FOUND = 'Lost', 'Found'

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    # Only what differs from the defaults.
    levels = models.JSONField(default=dict, blank=True)

    # Which new listings. No categories means all of them.
    listing_categories = models.ManyToManyField('listings.ListingType', blank=True)
    listing_selling = models.CharField(
        max_length=8, choices=[(ANY, 'Any'), (SALE, 'For sale'), (AUCTION, 'Auctions')], default=ANY,
    )
    listing_max_price = models.PositiveIntegerField(null=True, blank=True)
    # Any of these words or phrases, separated by commas. None means anything.
    listing_words = models.CharField(max_length=500, blank=True, default='')

    # Which new Lost & Found items.
    lnf_kind = models.CharField(
        max_length=8, choices=[(ANY, 'Any'), (LOST, 'Lost'), (FOUND, 'Found')], default=ANY,
    )
    lnf_words = models.CharField(max_length=500, blank=True, default='')

    # Which new opportunities. No categories means all of them.
    opportunity_categories = models.JSONField(default=list, blank=True)
    opportunity_words = models.CharField(max_length=500, blank=True, default='')

    # Which bids by other people.
    rival_bids = models.CharField(
        max_length=8, choices=[(EVERY, 'Every bid'), (OUTBID, 'When outbid')], default=EVERY,
    )

    # When not to make a noise. Alerts wait until it's over.
    quiet_from = models.TimeField(null=True, blank=True)
    quiet_to = models.TimeField(null=True, blank=True)

    class Meta:
        verbose_name_plural = 'preferences'

    def __str__(self):
        return f'Preferences of {self.user}'

    def level(self, kind):
        return self.levels.get(kind, DEFAULT_LEVELS[kind])

    def is_quiet(self, now=None):
        if self.quiet_from is None or self.quiet_to is None:
            return False
        time = timezone.localtime(now).time()
        if self.quiet_from <= self.quiet_to:
            return self.quiet_from <= time < self.quiet_to
        # Overnight.
        return time >= self.quiet_from or time < self.quiet_to


class NotificationManager(models.Manager):
    def visible(self):
        """Leaves out those about a post that a moderator has hidden."""
        return (
            self.exclude(listing__hidden=True).exclude(item__hidden=True).exclude(opportunity__hidden=True)
            .exclude(event__hidden=True).exclude(event__club__hidden=True)
        )


class Notification(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    kind = models.CharField(max_length=16, choices=[(kind, kind) for kind in DEFAULT_LEVELS])
    title = models.CharField(max_length=255)
    body = models.CharField(max_length=500)
    # What it's about. Deleting that deletes this.
    listing = models.ForeignKey('listings.Listing', on_delete=models.CASCADE, null=True, blank=True)
    item = models.ForeignKey('lnf.Item', on_delete=models.CASCADE, null=True, blank=True)
    opportunity = models.ForeignKey('careers.Opportunity', on_delete=models.CASCADE, null=True, blank=True)
    event = models.ForeignKey('clubs.Event', on_delete=models.CASCADE, null=True, blank=True)
    # Whether to show it on the phone.
    alert = models.BooleanField()
    read = models.BooleanField(default=False)
    created = models.DateTimeField(default=timezone.now, db_index=True)

    objects = NotificationManager()

    class Meta:
        ordering = ['-pk']

    def __str__(self):
        return self.title

    @property
    def path(self):
        """Where in the app it leads."""
        if self.listing_id:
            return f'/listings/{self.listing_id}'
        if self.item_id:
            return f'/lnf/{self.item_id}'
        if self.opportunity_id:
            return f'/careers/{self.opportunity_id}'
        return f'/events/{self.event_id}' if self.event_id else '/notifications'


class Follow(models.Model):
    """
    Someone's choice to be told about a listing, or not to be. Without one, the
    seller and whoever made a bid or an offer are told.
    """
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    listing = models.ForeignKey('listings.Listing', on_delete=models.CASCADE, related_name='follows')
    on = models.BooleanField()

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['user', 'listing'], name='one_follow_per_user_and_listing'),
        ]

    def __str__(self):
        return f"{self.user} {'follows' if self.on else 'muted'} {self.listing}"


class Device(models.Model):
    """
    A phone that checks for alerts in the background.

    It does so on any Wi-Fi network, unencrypted, so it has a token of its own
    that's good for nothing else. Logging out deletes this along with the login.
    """
    login = models.OneToOneField(settings.KNOX_TOKEN_MODEL, on_delete=models.CASCADE)
    digest = models.CharField(max_length=64, unique=True)
    # It hears about notifications after this one.
    start = models.BigIntegerField()
    created = models.DateTimeField(default=timezone.now)

    @staticmethod
    def make_digest(token):
        # Plain hashing will do, since tokens are long and random.
        return hashlib.sha256(token.encode()).hexdigest()

    @classmethod
    def register(cls, login):
        """Gives the phone's new token, which isn't kept."""
        token = secrets.token_urlsafe(32)
        last = Notification.objects.filter(user=login.user).first()
        cls.objects.update_or_create(login=login, defaults={
            'digest': cls.make_digest(token),
            'start': last.pk if last else 0,
            'created': timezone.now(),
        })
        return token
