"""
Clubs, and the events they hold. Moderators add clubs in the admin site and
choose who manages each. Managers post its events, and students subscribe.

The app is called "clubs" because `notifications.events` already has the name.
"""

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models, transaction
from django.db.models.signals import post_delete
from django.dispatch import receiver
from django.utils import timezone


class Club(models.Model):
    name = models.CharField(max_length=100, unique=True)
    about = models.TextField(max_length=2000, blank=True, default='')
    logo = models.ImageField(upload_to='clubs/logos', blank=True)
    # Who can post its events, and change what it says about itself.
    managers = models.ManyToManyField(settings.AUTH_USER_MODEL, blank=True, related_name='managed_clubs')
    hidden = models.BooleanField(default=False, help_text='Hides it, and its events, from everyone but its managers.')
    created = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class Subscription(models.Model):
    """Someone who wants to hear about a club's events."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    club = models.ForeignKey(Club, on_delete=models.CASCADE, related_name='subscriptions')

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['user', 'club'], name='subscribed_once_per_user_and_club'),
        ]

    def __str__(self):
        return f'{self.user} follows {self.club}'


class Venue(models.Model):
    """A place on campus that events are often held in, so that clashes there can be seen."""

    name = models.CharField(max_length=100, unique=True)
    active = models.BooleanField(default=True, help_text='Whether new events can be held there.')

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class Period(models.Model):
    """Part of the academic calendar, such as exams, shown on the calendar of events."""

    EXAMS, HOLIDAY, OTHER = 'exams', 'holiday', 'other'

    name = models.CharField(max_length=100)
    kind = models.CharField(max_length=8, choices=[(EXAMS, 'Exams'), (HOLIDAY, 'Holiday'), (OTHER, 'Other')])
    first_day = models.DateField()
    last_day = models.DateField()

    class Meta:
        ordering = ['first_day']

    def __str__(self):
        return self.name

    def clean(self):
        if self.first_day and self.last_day and self.last_day < self.first_day:
            raise ValidationError({'last_day': 'It has to be on or after the first day.'})


def drop_file(file, model, field):
    """Deletes an uploaded file once the change is saved, unless something else still uses it."""
    if file and not model.objects.filter(**{field: file.name}).exists():
        storage, name = file.storage, file.name
        transaction.on_commit(lambda: storage.delete(name))


@receiver(post_delete, sender=Club)
def delete_logo(sender, instance, **kwargs):
    drop_file(instance.logo, Club, 'logo')
