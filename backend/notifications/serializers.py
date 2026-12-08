from rest_framework import serializers

from careers.models import CATEGORIES
from listings.models import ListingType
from listings.serializers import RupeesField

from .models import DEFAULT_LEVELS, LEVELS, Notification, Preferences


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ['id', 'kind', 'title', 'body', 'path', 'created', 'read']


class LevelsField(serializers.Field):
    """How to tell someone about each thing. Can be given just the ones to change."""

    default_error_messages = {'invalid': "That isn't a choice."}

    def to_representation(self, levels):
        return {**DEFAULT_LEVELS, **levels}

    def to_internal_value(self, data):
        choices = dict(LEVELS)
        if not isinstance(data, dict) or not all(
            kind in DEFAULT_LEVELS and isinstance(level, str) and level in choices for kind, level in data.items()
        ):
            self.fail('invalid')
        return data


class PreferencesSerializer(serializers.ModelSerializer):
    levels = LevelsField()
    listing_categories = serializers.SlugRelatedField(slug_field='name', queryset=ListingType.objects.all(), many=True)
    listing_max_price = RupeesField(allow_null=True)
    opportunity_categories = serializers.ListField(
        child=serializers.ChoiceField(CATEGORIES), allow_empty=True, max_length=len(CATEGORIES),
    )

    class Meta:
        model = Preferences
        exclude = ['id', 'user']

    def validate(self, data):
        preferences = self.instance
        start = data.get('quiet_from', preferences.quiet_from)
        end = data.get('quiet_to', preferences.quiet_to)
        if (start is None) != (end is None):
            raise serializers.ValidationError({'detail': 'Quiet hours need a start and an end.'})
        return data

    def update(self, preferences, data):
        if 'levels' in data:
            data['levels'] = {**preferences.levels, **data['levels']}
        return super().update(preferences, data)
