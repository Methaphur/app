"""
Reminders of deadlines, for people who saved an opportunity.

Nothing runs in the background to send them on time. Instead, every request for
notifications calls send_due() first.
"""

from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from notifications import events

from .models import Opportunity

DAYS_BEFORE = (7, 1)

# Not as soon as the day begins, which is midnight.
FROM_HOUR = 9


def next_reminder(deadline, today):
    """The next day after today to remind people, if there is one."""
    days = (deadline - timedelta(days=before) for before in DAYS_BEFORE) if deadline else ()
    return min((day for day in days if day > today), default=None)


def send_due():
    now = timezone.localtime()
    if now.hour < FROM_HOUR:
        return
    today = now.date()
    for opportunity in Opportunity.objects.filter(remind_on__lte=today, closed=False, hidden=False):
        with transaction.atomic():
            # Someone else's request may be doing the same. Only one of them finds it unchanged.
            ours = Opportunity.objects.filter(
                pk=opportunity.pk, remind_on=opportunity.remind_on, deadline=opportunity.deadline, closed=False, hidden=False,
            ).update(remind_on=next_reminder(opportunity.deadline, today))
            # It has passed if nobody asked in time.
            if ours and opportunity.deadline and opportunity.deadline >= today:
                events.deadline_near(opportunity, (opportunity.deadline - today).days)
