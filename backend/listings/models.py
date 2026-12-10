from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone

from app.models import Post, Profile

# Seven digits, as in the app's forms.
MAX_RUPEES = 9_999_999


class Location(models.Model):
    location = models.CharField(max_length=100, unique=True)

    class Meta:
        ordering = ['pk']

    def __str__(self):
        return self.location


class Condition(models.Model):
    condition = models.CharField(max_length=100, unique=True)

    class Meta:
        ordering = ['pk']

    def __str__(self):
        return self.condition


class ListingType(models.Model):
    name = models.CharField(max_length=100, unique=True)

    class Meta:
        ordering = ['pk']

    def __str__(self):
        return self.name


class Listing(Post):
    title = models.CharField('Listing Title', max_length=200)
    # Protected, so that tidying up the choices can't delete people's listings.
    category = models.ForeignKey(ListingType, on_delete=models.PROTECT, verbose_name='Category')
    price = models.IntegerField('Price (in Rupees)', validators=[MinValueValidator(0)])
    location = models.ForeignKey(Location, on_delete=models.PROTECT, verbose_name='Location')
    condition = models.ForeignKey(Condition, on_delete=models.PROTECT, verbose_name='Item Condition')
    description = models.TextField('Description', max_length=2000)
    photo = models.ImageField(upload_to='listings/pics')
    sold = models.BooleanField(default=False)
    # Only if it was sold through the app.
    buyer = models.ForeignKey(Profile, on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    sold_price = models.IntegerField(null=True, blank=True)

    def __str__(self):
        return self.title


class Offer(models.Model):
    """What someone would pay for a listing. Only they and the seller can see it."""

    listing = models.ForeignKey(Listing, on_delete=models.CASCADE, related_name='offers')
    by = models.ForeignKey(Profile, on_delete=models.CASCADE)
    amount = models.PositiveIntegerField('Amount (in Rupees)', validators=[MaxValueValidator(MAX_RUPEES)])
    created = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ['-amount', 'created']
        constraints = [
            models.UniqueConstraint(fields=['listing', 'by'], name='one_offer_per_person_and_listing'),
        ]

    def __str__(self):
        return f'₹{self.amount} for {self.listing}'


class Auction(models.Model):
    """Makes a listing an auction. The listing's price is where it starts."""

    listing = models.OneToOneField(Listing, on_delete=models.CASCADE, related_name='auction')
    increment = models.PositiveIntegerField(
        'Smallest raise (in Rupees)', validators=[MinValueValidator(1), MaxValueValidator(MAX_RUPEES)],
    )
    buyout = models.PositiveIntegerField(
        'Buy-out price (in Rupees)', null=True, blank=True, validators=[MaxValueValidator(MAX_RUPEES)],
    )
    ends = models.DateTimeField()
    closed = models.DateTimeField(null=True, blank=True)
    # Whether people have been told that it ends soon.
    warned = models.BooleanField(default=False)

    class Meta:
        # For finding the ones to close, which happens all the time.
        indexes = [models.Index(fields=['ends'], condition=models.Q(closed=None), name='open_auctions')]

    def __str__(self):
        return str(self.listing)


class Bid(models.Model):
    """Everyone sees the amount. Only the seller sees who made it."""

    auction = models.ForeignKey(Auction, on_delete=models.CASCADE, related_name='bids')
    by = models.ForeignKey(Profile, on_delete=models.CASCADE)
    amount = models.PositiveIntegerField('Amount (in Rupees)', validators=[MaxValueValidator(MAX_RUPEES)])
    created = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ['-amount']
        constraints = [
            models.UniqueConstraint(fields=['auction', 'amount'], name='no_two_bids_the_same'),
        ]

    def __str__(self):
        return f'₹{self.amount} for {self.auction}'
