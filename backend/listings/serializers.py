from rest_framework import serializers

from app.posts import PostSerializer

from .models import Condition, Listing, ListingType, Location, Offer

RUPEES = 'Enter a whole number of rupees.'


def person(profile):
    return {'name': profile.user.name, 'email': profile.user.email}


class ListingSerializer(PostSerializer):
    category = serializers.SlugRelatedField(slug_field='name', queryset=ListingType.objects.all())
    condition = serializers.SlugRelatedField(slug_field='condition', queryset=Condition.objects.all())
    location = serializers.SlugRelatedField(slug_field='location', queryset=Location.objects.all())
    sale = serializers.SerializerMethodField()

    class Meta(PostSerializer.Meta):
        model = Listing
        fields = PostSerializer.Meta.fields + [
            'title', 'category', 'price', 'condition', 'location', 'description', 'sold', 'sale',
        ]
        extra_kwargs = {'price': {'error_messages': {
            'min_value': "The price can't be less than 0.",
            'invalid': RUPEES,
        }}}

    def get_sale(self, listing):
        """How it was sold, for the seller and the buyer. Left out of lists, like contact details."""
        if listing.buyer is None or isinstance(self.parent, serializers.ListSerializer):
            return None
        user = self.context['request'].user
        yours = listing.buyer.user_id == user.pk
        if not (yours or listing.op.user_id == user.pk):
            return None
        return {'price': listing.sold_price, 'buyer': person(listing.buyer), 'yours': yours}

    def update(self, listing, data):
        # It wasn't sold to them after all, or the seller sold it elsewhere.
        if data.get('sold', listing.sold) != listing.sold:
            listing.buyer = listing.sold_price = None
        return super().update(listing, data)


class OfferSerializer(serializers.ModelSerializer):
    mine = serializers.SerializerMethodField()
    by = serializers.SerializerMethodField()

    class Meta:
        model = Offer
        fields = ['id', 'amount', 'created', 'mine', 'by']
        read_only_fields = ['created']
        extra_kwargs = {'amount': {'error_messages': {
            'min_value': "An offer can't be less than 0.",
            'max_value': "That's too much.",
            'invalid': RUPEES,
        }}}

    def get_mine(self, offer):
        return offer.by.user_id == self.context['request'].user.pk

    def get_by(self, offer):
        """Only the seller gets to know."""
        return person(offer.by) if self.context.get('is_seller') else None
