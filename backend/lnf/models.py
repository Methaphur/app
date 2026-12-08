from django.db import models
from django.utils.timezone import localdate, now
from app.models import Profile

class Item(models.Model):
    op = models.ForeignKey(Profile, on_delete = models.SET_NULL, verbose_name = 'Owner', null = True)
    kind = models.CharField(max_length = 200, default = 'Lost',
            choices = [('Lost', 'Lost'), ('Found', 'Found')],
            verbose_name = 'Lost/Found')
    location = models.CharField(max_length = 200)
    date = models.DateField(default = localdate, verbose_name = 'Lost or found on')
    created = models.DateTimeField(default = now)
    category = models.CharField(max_length = 200, verbose_name='Category')
    desc = models.TextField(verbose_name = 'Description of the Item')
    image = models.ImageField(upload_to='lnf/pics', blank = True, null = True)
    claimed = models.BooleanField(default = False)

    class Meta:
        ordering = ['-created', '-date']

    def __str__(self):
        return f"{self.kind}: {self.category} at {self.location} on {self.date:%a, %d %b %Y}"
