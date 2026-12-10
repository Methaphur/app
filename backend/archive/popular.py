"""
What students are opening in the archive: by their batch and school, then their
batch, then everyone, so that there's always something to suggest.
"""

from datetime import timedelta

from django.db import transaction
from django.db.models import F, Sum
from django.utils import timezone

from .models import CourseOpens

WEEKS = 8
SHOW = 6


def monday(day):
    return day - timedelta(days=day.weekday())


def count_open(course, profile):
    """Adds one to this week's count for the course, for the profile's batch and school."""
    batch, school = (profile.batch, profile.school) if profile else (None, None)
    row = {'course': course, 'week': monday(timezone.localdate()), 'batch': batch, 'school': school}
    with transaction.atomic():
        # Two at once may each add a row. That's harmless, as the rows are summed.
        if not CourseOpens.objects.filter(**row).update(count=F('count') + 1):
            CourseOpens.objects.create(**row, count=1)


def popular(courses, profile):
    """Up to SHOW courses, most opened first, and whose opens they are."""
    opens = CourseOpens.objects.filter(
        week__gte=monday(timezone.localdate()) - timedelta(weeks=WEEKS - 1), course__in=courses,
    )
    batch, school = (profile.batch, profile.school) if profile else (None, None)
    groups = []
    if batch and school:
        groups.append((f'Popular with {batch} · {school.abbr.upper()}', opens.filter(batch=batch, school=school)))
    if batch:
        groups.append((f'Popular with {batch}', opens.filter(batch=batch)))
    groups.append(('Popular in the archive', opens))

    found, label = [], ''
    for group_label, group in groups:
        rows = (
            group.exclude(course__in=found).values('course').annotate(opens=Sum('count'))
            .order_by('-opens', 'course__code')[:SHOW - len(found)]
        )
        more = [row['course'] for row in rows]
        if more and not label:
            label = group_label
        found += more
        if len(found) >= SHOW:
            break
    by_id = courses.in_bulk(found)
    return label, [by_id[pk] for pk in found]
