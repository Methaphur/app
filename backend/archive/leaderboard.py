"""Who has uploaded the most to the archive, in each round."""

from django.db.models import Count
from django.utils import timezone

from .models import LeaderboardRound

TOP = 10


def started_rounds():
    """Newest first, each with when it ended, or None for the current one."""
    rounds = list(LeaderboardRound.objects.filter(start__lte=timezone.now()))
    ends = [None] + [each.start for each in rounds[:-1]]
    return list(zip(rounds, ends))


def standings(items, start, end):
    """Everyone who uploaded in [start, end), most first. Equal counts share a rank."""
    items = items.filter(anonymous=False, op__isnull=False, time__gte=start)
    if end is not None:
        items = items.filter(time__lt=end)
    rows = items.values('op', 'op__name').annotate(uploads=Count('id')).order_by('-uploads', 'op__name', 'op')
    ranked = []
    for place, row in enumerate(rows, 1):
        rank = ranked[-1]['rank'] if ranked and ranked[-1]['uploads'] == row['uploads'] else place
        ranked.append({'rank': rank, 'user': row['op'], 'name': row['op__name'], 'uploads': row['uploads']})
    return ranked
