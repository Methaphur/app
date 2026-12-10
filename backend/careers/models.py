from django.conf import settings
from django.db import models

from app.models import Post

# As people see them. The app's forms have the same list.
CATEGORIES = [
    'Internship', 'PhD', 'Conference', 'Workshop or school', 'Job or postdoc', 'Scholarship or exam', 'Talk or event',
]


class Opportunity(Post):
    category = models.CharField(max_length=50, choices=[(name, name) for name in CATEGORIES])
    title = models.CharField(max_length=200)
    # Who's offering it, and perhaps where.
    organisation = models.CharField(max_length=200)
    description = models.TextField(max_length=5000)
    link = models.URLField(max_length=500, blank=True, default='')
    # The last day to apply. For a talk, the day of it.
    deadline = models.DateField(null=True, blank=True, db_index=True)
    photo = models.ImageField(upload_to='careers/pics', blank=True)
    closed = models.BooleanField(default=False)
    # When to next remind everyone who saved it.
    remind_on = models.DateField(null=True, blank=True, db_index=True, editable=False)

    class Meta(Post.Meta):
        verbose_name_plural = 'opportunities'

    def __str__(self):
        return f'{self.category}: {self.title}'


class Saved(models.Model):
    """Someone who wants to be reminded of an opportunity."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    opportunity = models.ForeignKey(Opportunity, on_delete=models.CASCADE, related_name='saves')

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['user', 'opportunity'], name='saved_once_per_user_and_opportunity'),
        ]

    def __str__(self):
        return f'{self.user} saved {self.opportunity}'
