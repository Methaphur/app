from datetime import timedelta

from django.db import transaction
from django.utils import timezone
from django.utils.timezone import localdate
from rest_framework import serializers

from app.photos import PhotoField
from careers.serializers import LinkField, OptionalDateField

from .models import Club, Event, Period, Series, Venue
from .reminders import remind_at


class ClubSerializer(serializers.ModelSerializer):
    logo = PhotoField(required=False, allow_null=True)
    # Looked up by the views.
    manages = serializers.BooleanField(read_only=True)
    subscribed = serializers.BooleanField(read_only=True)
    subscribers = serializers.IntegerField(read_only=True)
    upcoming = serializers.IntegerField(read_only=True)

    class Meta:
        model = Club
        fields = ['id', 'name', 'about', 'logo', 'hidden', 'manages', 'subscribed', 'subscribers', 'upcoming']
        # Moderators name and hide clubs.
        read_only_fields = ['name', 'hidden']

    def update(self, club, data):
        old = club.logo
        storage, name = old.storage, old.name
        club = super().update(club, data)
        if name and name != club.logo.name:
            transaction.on_commit(lambda: storage.delete(name))
        return club


class VenueSerializer(serializers.ModelSerializer):
    class Meta:
        model = Venue
        fields = ['id', 'name']


class PeriodSerializer(serializers.ModelSerializer):
    class Meta:
        model = Period
        fields = ['id', 'name', 'kind', 'first_day', 'last_day']


class OnSerializer(serializers.Serializer):
    on = serializers.BooleanField()



# How far ahead a series can go, and so how many times.
MAX_SERIES = timedelta(days=183)
# How long one event can last, such as a fest.
MAX_LENGTH = timedelta(days=14)


def occurrences(start, end, repeat, until):
    """The start and end of each time a series is on."""
    step = timedelta(days=Series.DAYS_APART[repeat])
    times = []
    while localdate(start) <= until:
        times.append((start, end))
        start, end = start + step, end + step
    return times


class EventSerializer(serializers.ModelSerializer):
    club = serializers.PrimaryKeyRelatedField(queryset=Club.objects.all())
    club_name = serializers.CharField(source='club.name', read_only=True)
    venue = serializers.PrimaryKeyRelatedField(queryset=Venue.objects.all(), required=False, allow_null=True)
    venue_name = serializers.CharField(source='venue.name', read_only=True, default=None)
    link = LinkField()
    poster = PhotoField(required=False, allow_null=True)
    # Only for a new event.
    repeat = serializers.ChoiceField(['', *Series.DAYS_APART], required=False, allow_blank=True, write_only=True)
    until = OptionalDateField(write_only=True)
    series = serializers.SerializerMethodField()
    manages = serializers.SerializerMethodField()
    interested = serializers.SerializerMethodField()
    interest_count = serializers.SerializerMethodField()

    class Meta:
        model = Event
        fields = [
            'id', 'club', 'club_name', 'title', 'category', 'description', 'start', 'end', 'venue', 'venue_name',
            'place', 'link', 'poster', 'cancelled', 'hidden', 'series', 'repeat', 'until', 'manages', 'interested',
            'interest_count', 'created',
        ]
        read_only_fields = ['hidden', 'created']

    # Looked up by the views. A new event is its poster's, and nobody is interested yet.
    def get_manages(self, event):
        return getattr(event, 'manages', True)

    def get_interested(self, event):
        return getattr(event, 'interested', False)

    def get_interest_count(self, event):
        return getattr(event, 'interest_count', 0)

    def get_series(self, event):
        series = event.series
        return {'repeat': series.repeat, 'until': series.until} if series else None

    def validate_club(self, club):
        if self.instance is not None:
            if club != self.instance.club:
                raise serializers.ValidationError("An event can't move to another club.")
        elif not club.managers.filter(pk=self.context['request'].user.pk).exists():
            raise serializers.ValidationError("You don't manage that club.")
        return club

    def validate_venue(self, venue):
        unchanged = self.instance is not None and venue == self.instance.venue
        if venue is not None and not venue.active and not unchanged:
            raise serializers.ValidationError("Events aren't held there any more.")
        return venue

    def validate(self, data):
        old = self.instance
        start = data.get('start', old and old.start)
        end = data.get('end', old and old.end)
        errors = {}
        if start and end and end <= start:
            errors['end'] = 'It has to end after it starts.'
        elif start and end and end - start > MAX_LENGTH:
            errors['end'] = f'An event can last {MAX_LENGTH.days} days at most.'
        # One that has started can stay, so that the rest can still be edited.
        if start and start < timezone.now() and not (old and start == old.start):
            errors['start'] = "That's in the past."
        venue = data.get('venue', old and old.venue)
        place = data.get('place', old.place if old else '')
        if venue is None and not place.strip():
            errors['place'] = 'Say where it is.'
        repeat, until = data.pop('repeat', ''), data.pop('until', None)
        # Only a new event can start a series.
        if old is not None:
            repeat = ''
        if repeat and start:
            if until is None:
                errors['until'] = 'Say when it stops repeating.'
            elif until < localdate(start):
                errors['until'] = "That's before it starts."
            elif until > localdate(start) + MAX_SERIES:
                errors['until'] = 'It can repeat for six months at most. Post it again after that.'
        if errors:
            raise serializers.ValidationError(errors)
        if repeat:
            data['times'] = occurrences(start, end, repeat, until)
            data['series'] = Series(club=data['club'], repeat=repeat, until=until)
        return data

    def create(self, data):
        times = data.pop('times', None)
        series = data.pop('series', None)
        if series is None:
            return super().create({**data, 'remind_at': remind_at(data['start'])})
        series.save()
        first = None
        for start, end in times:
            event = Event.objects.create(**{
                **data, 'series': series, 'start': start, 'end': end, 'remind_at': remind_at(start),
                # They share the first one's copy of the poster.
                **({'poster': first.poster.name} if first and first.poster else {}),
            })
            first = first or event
        return first


class ClashQuerySerializer(serializers.Serializer):
    start = serializers.DateTimeField()
    end = serializers.DateTimeField()
    venue = serializers.PrimaryKeyRelatedField(queryset=Venue.objects.all(), required=False, allow_null=True)
    repeat = serializers.ChoiceField(['', *Series.DAYS_APART], required=False, allow_blank=True)
    until = OptionalDateField()
    # The event being edited, and whether the rest of its series is too.
    exclude = serializers.PrimaryKeyRelatedField(queryset=Event.objects.all(), required=False, allow_null=True)
    scope = serializers.ChoiceField(['', 'upcoming'], required=False, allow_blank=True)

    def validate(self, data):
        start, end, until = data['start'], data['end'], data.get('until')
        if end <= start or end - start > MAX_LENGTH:
            raise serializers.ValidationError({'end': "That isn't a time an event can take."})
        repeat = data.get('repeat')
        if repeat and until and localdate(start) <= until <= localdate(start) + MAX_SERIES:
            data['times'] = occurrences(start, end, repeat, until)
        else:
            data['times'] = [(start, end)]
        return data


class ClashSerializer(serializers.ModelSerializer):
    """Another event at the same time."""
    club_name = serializers.CharField(source='club.name')
    venue_name = serializers.CharField(source='venue.name', default=None)
    same_venue = serializers.BooleanField(default=False)

    class Meta:
        model = Event
        fields = ['id', 'title', 'club_name', 'start', 'end', 'venue_name', 'place', 'same_venue']
