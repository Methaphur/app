from datetime import date, datetime, time, timedelta
from functools import reduce
from operator import or_

from django.db import transaction
from django.db.models import Count, Exists, OuterRef, Q, Subquery
from django.db.models.functions import Coalesce
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils.text import slugify
from django.utils import timezone
from rest_framework import generics
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated, IsAuthenticatedOrReadOnly
from rest_framework.response import Response
from rest_framework.views import APIView

from notifications import events as tell

from .ics import calendar
from .models import Club, Event, Interest, Period, Subscription, Venue, drop_file
from .reminders import remind_at
from .permissions import EventThrottle, FollowThrottle, ManagesOrReadOnly
from .serializers import (
    ClashQuerySerializer, ClashSerializer, ClubSerializer, EventSerializer, OnSerializer, PeriodSerializer,
    VenueSerializer,
)

# The longest stretch of days the calendar can ask for at once.
MAX_RANGE = timedelta(days=62)
# How long events stay in a club's calendar after they're over.
KEPT_IN_CALENDARS = timedelta(days=30)
# What's changed about an event that people would want to know.
NEWS = ('start', 'end', 'venue_id', 'place', 'cancelled')


def count(queryset, field):
    """How many rows `queryset` has, for each `field`, which it filters by OuterRef."""
    counts = queryset.order_by().values(field).annotate(n=Count('pk')).values('n')
    return Coalesce(Subquery(counts[:1]), 0)


def date_param(request, name):
    """A date from the query, or None if it's missing or wrong."""
    try:
        return date.fromisoformat(request.query_params.get(name, ''))
    except ValueError:
        return None


def start_of(day):
    return timezone.make_aware(datetime.combine(day, time()))


def on_days(first, last):
    """Events that are on at some time during these days."""
    return Q(start__lt=start_of(last + timedelta(days=1)), end__gt=start_of(first))


class ClubView(generics.GenericAPIView):
    serializer_class = ClubSerializer
    permission_classes = [IsAuthenticatedOrReadOnly, ManagesOrReadOnly]
    throttle_classes = [EventThrottle]

    def get_queryset(self):
        # Nobody, if they're logged out.
        user = self.request.user.pk
        clubs = Club.objects.annotate(
            manages=Exists(Club.managers.through.objects.filter(club=OuterRef('pk'), user=user)),
            subscribed=Exists(Subscription.objects.filter(club=OuterRef('pk'), user=user)),
            subscribers=count(Subscription.objects.filter(club=OuterRef('pk')), 'club'),
            upcoming=count(
                Event.objects.filter(club=OuterRef('pk'), end__gt=timezone.now(), hidden=False, cancelled=False), 'club',
            ),
        )
        return clubs.filter(Q(hidden=False) | Q(manages=True))


class ClubList(ClubView, generics.ListAPIView):
    # There are only a few dozen.
    pagination_class = None

    def filter_queryset(self, clubs):
        params = self.request.query_params
        if 'subscribed' in params:
            clubs = clubs.filter(subscribed=True)
        if 'managed' in params:
            clubs = clubs.filter(manages=True)
        for word in params.get('q', '').split():
            clubs = clubs.filter(Q(name__icontains=word) | Q(about__icontains=word))
        return clubs


class ClubDetail(ClubView, generics.RetrieveUpdateAPIView):
    http_method_names = ['get', 'head', 'options', 'patch']


class Subscribe(ClubView):
    """Whether you hear about a club's events."""
    permission_classes = [IsAuthenticated]
    throttle_classes = [FollowThrottle]

    def put(self, request, pk):
        club = self.get_object()
        serializer = OnSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        if serializer.validated_data['on']:
            Subscription.objects.get_or_create(user=request.user, club=club)
        else:
            Subscription.objects.filter(user=request.user, club=club).delete()
        return Response(status=204)


class VenueList(generics.ListAPIView):
    queryset = Venue.objects.filter(active=True)
    serializer_class = VenueSerializer
    pagination_class = None


class PeriodList(generics.ListAPIView):
    """Exams, holidays and so on between two days, or from today on."""
    serializer_class = PeriodSerializer
    pagination_class = None

    def get_queryset(self):
        start = date_param(self.request, 'from') or timezone.localdate()
        periods = Period.objects.filter(last_day__gte=start)
        end = date_param(self.request, 'to')
        return periods.filter(first_day__lte=end) if end else periods



class EventView(generics.GenericAPIView):
    serializer_class = EventSerializer
    permission_classes = [IsAuthenticatedOrReadOnly, ManagesOrReadOnly]
    throttle_classes = [EventThrottle]

    def get_queryset(self):
        user = self.request.user.pk
        events = Event.objects.select_related('club', 'venue', 'series').annotate(
            manages=Exists(Club.managers.through.objects.filter(club=OuterRef('club'), user=user)),
            interested=Exists(Interest.objects.filter(event=OuterRef('pk'), user=user)),
            interest_count=count(Interest.objects.filter(event=OuterRef('pk')), 'event'),
        )
        return events.filter(Q(hidden=False, club__hidden=False) | Q(manages=True))


class EventList(EventView, generics.ListCreateAPIView):
    """
    Upcoming events, soonest first. Or all those on between two days, for a
    calendar, without pages. Or, with `past`, those that are over.
    """

    def days(self):
        params = self.request.query_params
        if 'from' not in params and 'to' not in params:
            return None
        first, last = date_param(self.request, 'from'), date_param(self.request, 'to')
        if first is None or last is None or last < first or last - first > MAX_RANGE:
            raise ValidationError({'detail': f'Give two days, up to {MAX_RANGE.days} days apart.'})
        return first, last

    def filter_queryset(self, events):
        params, user = self.request.query_params, self.request.user.pk
        if params.get('club', '').isdigit():
            events = events.filter(club=params['club'])
        if params.get('category'):
            events = events.filter(category=params['category'])
        if 'subscribed' in params:
            events = events.filter(Exists(Subscription.objects.filter(club=OuterRef('club'), user=user)))
        if 'interested' in params:
            events = events.filter(interested=True)
        if 'managed' in params:
            events = events.filter(manages=True)
        for word in params.get('q', '').split():
            events = events.filter(
                Q(title__icontains=word) | Q(description__icontains=word) | Q(club__name__icontains=word)
                | Q(venue__name__icontains=word) | Q(place__icontains=word),
            )
        days, now = self.days(), timezone.now()
        if days:
            # Plenty for a month. The calendar only shows how many there are on busy days.
            return events.filter(on_days(*days)).order_by('start')[:1000]
        if 'past' in params:
            return events.filter(end__lte=now).order_by('-start')
        return events.filter(end__gt=now).order_by('start')

    def paginate_queryset(self, events):
        return None if self.days() else super().paginate_queryset(events)

    @transaction.atomic
    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)
        tell.new_event(serializer.instance, self.request.user.pk)


class EventDetail(EventView, generics.RetrieveUpdateAPIView):
    """
    Managers change an event, or cancel it. With `?scope=upcoming`, the change
    is also made to the rest of its series. Moderators delete events.
    """
    http_method_names = ['get', 'head', 'options', 'patch']

    @transaction.atomic
    def perform_update(self, serializer):
        event = serializer.instance
        if event.end <= timezone.now():
            raise ValidationError({'detail': "It's over, so it can't be changed."})
        before = {field: getattr(event, field) for field in NEWS}
        old_poster = event.poster
        serializer.save()
        news = before != {field: getattr(event, field) for field in NEWS}
        if news:
            event.sequence += 1
            event.remind_at = remind_at(event.start)
            event.save(update_fields=['sequence', 'remind_at'])
        rest = []
        if self.request.query_params.get('scope') == 'upcoming' and event.series_id:
            rest = self.change_rest(event, before, serializer.validated_data, news)
        if old_poster.name != event.poster.name:
            drop_file(old_poster, Event, 'poster')
        if news:
            tell.event_changed(event, self.request.user.pk, before['cancelled'], rest)

    def change_rest(self, event, before, changes, news):
        """
        Makes the same change to the rest of the series, moving each by as much
        as this one moved. Gives the events it changed.
        """
        moved_start, moved_end = event.start - before['start'], event.end - before['end']
        rest = list(Event.objects.filter(series=event.series_id, start__gt=before['start'], end__gt=timezone.now()).exclude(pk=event.pk))
        for other in rest:
            for field, value in changes.items():
                if field not in ('start', 'end', 'club'):
                    setattr(other, field, event.poster.name if field == 'poster' else value)
            other.start += moved_start
            other.end += moved_end
            other.sequence += news
            other.remind_at = remind_at(other.start) if news else other.remind_at
            other.save()
        return rest


class Interested(EventView):
    """Whether you're reminded of an event."""
    permission_classes = [IsAuthenticated]
    throttle_classes = [FollowThrottle]

    def put(self, request, pk):
        event = self.get_object()
        serializer = OnSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        if serializer.validated_data['on']:
            Interest.objects.get_or_create(user=request.user, event=event)
        else:
            Interest.objects.filter(user=request.user, event=event).delete()
        return Response(status=204)


class Clashes(APIView):
    """
    What else is on when an event is planned, and on that day. Clubs are only
    warned. They can still hold events at the same time.
    """

    # Enough to show, and to say that a time is busy.
    MOST = 30

    def get(self, request):
        query = ClashQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        query = query.validated_data
        times, venue, editing = query['times'], query.get('venue'), query.get('exclude')

        events = Event.objects.filter(hidden=False, club__hidden=False, cancelled=False).select_related('club', 'venue')
        if editing:
            events = events.exclude(pk=editing.pk)
            if query.get('scope') == 'upcoming' and editing.series_id:
                events = events.exclude(series=editing.series_id, start__gt=editing.start)
        at_once = events.filter(reduce(or_, (Q(start__lt=end, end__gt=start) for start, end in times)))
        clashes = sorted(at_once[:self.MOST], key=lambda event: (event.venue != venue or venue is None, event.start))
        for event in clashes:
            event.same_venue = venue is not None and event.venue == venue

        days = [(timezone.localdate(start), timezone.localdate(end)) for start, end in times]
        periods = Period.objects.filter(reduce(or_, (Q(first_day__lte=last, last_day__gte=first) for first, last in days)))
        first_day = timezone.localdate(times[0][0])
        that_day = events.filter(on_days(first_day, first_day)).order_by('start')[:self.MOST]
        return Response({
            'clashes': ClashSerializer(clashes, many=True).data,
            'periods': PeriodSerializer(periods, many=True).data,
            'that_day': ClashSerializer(that_day, many=True).data,
        })


def ics(request, name, events):
    def page(event):
        return request.build_absolute_uri(f'/events/{event.pk}')

    response = HttpResponse(calendar(name, events, page), content_type='text/calendar; charset=utf-8')
    response['Content-Disposition'] = f'attachment; filename="{slugify(name) or "events"}.ics"'
    return response


def club_calendar(request, pk):
    """
    A club's events, for calendar apps to subscribe to. Google's servers can't
    reach the LAN, so it's for apps on the phone, such as ICSx⁵.
    """
    club = get_object_or_404(Club, pk=pk, hidden=False)
    events = club.events.filter(hidden=False, end__gt=timezone.now() - KEPT_IN_CALENDARS).select_related('club', 'venue')
    return ics(request, club.name, events)


def event_calendar(request, pk):
    """One event, for adding to a calendar app."""
    event = get_object_or_404(Event.objects.select_related('club', 'venue'), pk=pk, hidden=False, club__hidden=False)
    return ics(request, event.title, [event])
