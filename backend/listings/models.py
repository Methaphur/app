from django.core.validators import MinValueValidator
from django.db import models

from app.models import Post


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

    def __str__(self):
        return self.title
