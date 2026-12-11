"""
Counts how many people use the app and each of its sections, without knowing who.

The phone or browser remembers which periods it has already been counted in, and
says which are new. The server only adds one to those counters.
"""

from datetime import timedelta

from django.db import IntegrityError, transaction
from django.db.models import F
from django.utils import timezone

from .models import Usage


def period_start(period, day):
    if period == 'week':
        return day - timedelta(days=day.weekday())
    if period == 'month':
        return day.replace(day=1)
    return day


def count_use(sections, platform, version):
    """Adds one to each listed period's count, for each section: {section: [period, ...]}."""
    today = timezone.localdate()
    for section, periods in sections.items():
        for period in periods:
            row = {'period': period, 'start': period_start(period, today),
                   'section': section, 'platform': platform, 'version': version}
            if Usage.objects.filter(**row).update(count=F('count') + 1):
                continue
            try:
                with transaction.atomic():
                    Usage.objects.create(**row, count=1)
            except IntegrityError:  # Someone else made the row first.
                Usage.objects.filter(**row).update(count=F('count') + 1)
