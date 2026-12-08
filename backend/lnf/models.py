from django.db import models
from django.utils.timezone import localdate

from app.models import Post

CATEGORIES = [
    'Badminton Racket', 'Bag', 'Book', 'Charger', 'Debit/Credit Card', 'Earphones', 'Keys', 'Money',
    'Notebook', 'Phone', 'Spectacles', 'Umbrella', 'Wallet', 'Water Bottle', 'Other',
]


class Item(Post):
    kind = models.CharField('Lost/Found', max_length=200, choices=[('Lost', 'Lost'), ('Found', 'Found')], default='Lost')
    category = models.CharField(max_length=200, choices=[(name, name) for name in CATEGORIES])
    location = models.CharField(max_length=200)
    date = models.DateField('Lost or found on', default=localdate)
    desc = models.TextField('Description of the Item', max_length=2000)
    photo = models.ImageField(upload_to='lnf/pics', blank=True)
    claimed = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.kind}: {self.category} at {self.location} on {self.date:%a, %d %b %Y}"
