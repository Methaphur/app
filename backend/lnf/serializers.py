from django.utils.timezone import localdate
from rest_framework import serializers

from app.photos import PhotoField
from app.posts import PostSerializer

from .models import Item


class ItemSerializer(PostSerializer):
    photo = PhotoField(required=False, allow_null=True)
    description = serializers.CharField(source='desc', max_length=2000)

    class Meta(PostSerializer.Meta):
        model = Item
        fields = PostSerializer.Meta.fields + ['kind', 'category', 'location', 'date', 'description', 'claimed']
        extra_kwargs = {'kind': {'required': True}}

    def validate_date(self, date):
        if date > localdate():
            raise serializers.ValidationError("That's in the future.")
        return date
