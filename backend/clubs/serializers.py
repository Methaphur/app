from django.db import transaction
from rest_framework import serializers

from app.photos import PhotoField

from .models import Club, Period, Venue


class ClubSerializer(serializers.ModelSerializer):
    logo = PhotoField(required=False, allow_null=True)
    # Looked up by the views.
    manages = serializers.BooleanField(read_only=True)
    subscribed = serializers.BooleanField(read_only=True)
    subscribers = serializers.IntegerField(read_only=True)

    class Meta:
        model = Club
        fields = ['id', 'name', 'about', 'logo', 'hidden', 'manages', 'subscribed', 'subscribers']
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

