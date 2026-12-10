from django.db import transaction
from rest_framework import serializers

from app.posts import PostSerializer

from . import auctions
from .models import MAX_RUPEES, Bid, Condition, Listing, ListingType, Location, Offer

RUPEES = 'Enter a whole number of rupees.'


def person(profile):
    return {'name': profile.user.name, 'email': profile.user.email}


class RupeesField(serializers.IntegerField):
    default_error_messages = {
        'invalid': RUPEES,
        'min_value': 'Enter at least {min_value}.',
        'max_value': "That's too much.",
    }

    def __init__(self, min_value=0, **kwargs):
        super().__init__(min_value=min_value, max_value=MAX_RUPEES, **kwargs)

    def validate_empty_values(self, data):
        # What a form sends for a field left blank.
        return super().validate_empty_values(None if data == '' else data)


class MinutesField(serializers.IntegerField):
    default_error_messages = {
        'invalid': 'Enter a whole number.',
        'min_value': 'An auction lasts at least 10 minutes.',
        'max_value': 'An auction lasts at most 30 days.',
    }

    def __init__(self, **kwargs):
        super().__init__(min_value=auctions.MIN_MINUTES, max_value=auctions.MAX_MINUTES, **kwargs)


class ListingSerializer(PostSerializer):
    category = serializers.SlugRelatedField(slug_field='name', queryset=ListingType.objects.all())
    condition = serializers.SlugRelatedField(slug_field='condition', queryset=Condition.objects.all())
    location = serializers.SlugRelatedField(slug_field='location', queryset=Location.objects.all())
    sale = serializers.SerializerMethodField()
    auction = serializers.SerializerMethodField()
    # To make it an auction. How long it lasts can't be edited, only set again by reopening it.
    minutes = MinutesField(required=False, write_only=True)
    increment = RupeesField(min_value=1, required=False, write_only=True)
    buyout = RupeesField(min_value=1, required=False, allow_null=True, write_only=True)

    class Meta(PostSerializer.Meta):
        model = Listing
        fields = PostSerializer.Meta.fields + [
            'title', 'category', 'price', 'condition', 'location', 'description', 'sold', 'sale', 'auction', 'minutes', 'increment', 'buyout',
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

    def get_auction(self, listing):
        auction = getattr(listing, 'auction', None)
        if auction is None:
            return None
        # Counted by the views. A new listing has none.
        highest = getattr(listing, 'highest', None)
        user = self.context['request'].user
        return {
            'increment': auction.increment,
            'buyout': auction.buyout,
            'ends': serializers.DateTimeField().to_representation(auction.ends),
            'closed': auction.closed and serializers.DateTimeField().to_representation(auction.closed),
            'bids': getattr(listing, 'bid_count', 0),
            'highest': highest,
            'next': auctions.next_bid(listing.price, auction.increment, auction.buyout, highest),
            'winning': highest is not None and listing.highest_user == user.pk,
        }

    def validate(self, data):
        listing = self.instance
        auction = getattr(listing, 'auction', None)
        if listing is None:
            if 'minutes' in data:
                if 'increment' not in data:
                    raise serializers.ValidationError({'increment': RUPEES})
                self.check_buyout(data['price'], data.get('buyout'))
            return data
        data.pop('minutes', None)
        if auction is None:
            return data
        if data.pop('sold', listing.sold) != listing.sold:
            raise serializers.ValidationError({'detail': 'Close or re-open the auction instead.'})
        price, increment, buyout = (
            data.get('price', listing.price),
            data.get('increment', auction.increment),
            data.get('buyout', auction.buyout),
        )
        if (price, increment, buyout) != (listing.price, auction.increment, auction.buyout):
            if auction.closed or auction.bids.exists():
                raise serializers.ValidationError({'detail': "The prices can't change once someone has bid, or it's over."})
            self.check_buyout(price, buyout)
        return data

    def check_buyout(self, price, buyout):
        if buyout is not None and buyout <= price:
            raise serializers.ValidationError({'buyout': 'This has to be more than the starting price.'})

    @transaction.atomic
    def create(self, data):
        minutes, terms = data.pop('minutes', None), self.pop_terms(data)
        listing = super().create(data)
        if minutes is not None:
            auctions.start(listing, minutes, **terms)
        return listing

    def pop_terms(self, data):
        return {name: data.pop(name) for name in ('increment', 'buyout') if name in data}

    @transaction.atomic
    def update(self, listing, data):
        terms = self.pop_terms(data)
        auction = getattr(listing, 'auction', None)
        if terms and auction:
            for name, value in terms.items():
                setattr(auction, name, value)
            auction.save(update_fields=list(terms))
        # It wasn't sold to them after all, or the seller sold it elsewhere.
        if data.get('sold', listing.sold) != listing.sold:
            listing.buyer = listing.sold_price = None
        return super().update(listing, data)


class OfferSerializer(serializers.ModelSerializer):
    amount = RupeesField()
    mine = serializers.SerializerMethodField()
    by = serializers.SerializerMethodField()

    class Meta:
        model = Offer
        fields = ['id', 'amount', 'created', 'mine', 'by']
        read_only_fields = ['created']

    def get_mine(self, offer):
        return offer.by.user_id == self.context['request'].user.pk

    def get_by(self, offer):
        """Only the seller gets to know."""
        return person(offer.by) if self.context.get('is_seller') else None


class BidSerializer(OfferSerializer):
    class Meta(OfferSerializer.Meta):
        model = Bid


class ReopenSerializer(serializers.Serializer):
    minutes = MinutesField()
    bids = serializers.ChoiceField([auctions.KEEP, auctions.DROP_HIGHEST, auctions.CLEAR])
