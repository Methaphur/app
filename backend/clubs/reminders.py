"""
Reminders of events, for people who said they're interested.

Nothing runs in the background to send them on time. Instead, every request for
notifications calls send_due() first.
"""

from datetime import datetime, time, timedelta

from django.db import transaction
from django.utils import timezone

from notifications import events

from .models import Event

BEFORE = timedelta(hours=2)
# Events earlier than this are reminded of the evening before, not in the night.
EARLY = time(10)
EVENING = time(20)


def remind_at(start, now=None):
    """When to remind people of an event starting then, if it isn't too late."""
    local = timezone.localtime(start)
    if local.time() < EARLY:
        at = timezone.make_aware(datetime.combine(local.date() - timedelta(days=1), EVENING))
    else:
        at = start - BEFORE
    return at if at > (now or timezone.now()) else None


def send_due():
    now = timezone.now()
    for event in Event.objects.filter(remind_at__lte=now).select_related('club', 'venue'):
        with transaction.atomic():
            # Someone else's request may be doing the same. Only one of them finds it unchanged.
            ours = Event.objects.filter(pk=event.pk, remind_at=event.remind_at, start=event.start).update(remind_at=None)
            # It has started if nobody asked in time.
            if ours and event.start > now and not (event.cancelled or event.hidden or event.club.hidden):
                events.event_soon(event)
