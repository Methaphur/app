from rest_framework import serializers

from app.posts import PostSerializer

from .models import Condition, Listing, ListingType, Location


class ListingSerializer(PostSerializer):
    category = serializers.SlugRelatedField(slug_field='name', queryset=ListingType.objects.all())
    condition = serializers.SlugRelatedField(slug_field='condition', queryset=Condition.objects.all())
    location = serializers.SlugRelatedField(slug_field='location', queryset=Location.objects.all())

    class Meta(PostSerializer.Meta):
        model = Listing
        fields = PostSerializer.Meta.fields + [
            'title', 'category', 'price', 'condition', 'location', 'description', 'sold',
        ]
        extra_kwargs = {'price': {'error_messages': {
            'min_value': "The price can't be less than 0.",
            'invalid': 'Enter a whole number of rupees.',
        }}}
