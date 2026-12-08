from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import SAFE_METHODS, IsAuthenticated, IsAuthenticatedOrReadOnly
from rest_framework.response import Response
from rest_framework.views import APIView

from app.posts import PostDetail, PostList, PostView
from app.throttling import ContributionThrottle

from .models import Condition, Listing, ListingType, Location, Offer
from .serializers import ListingSerializer, OfferSerializer

LISTINGS = Listing.objects.select_related('category', 'condition', 'location')


class ListingList(PostList):
    queryset = LISTINGS
    serializer_class = ListingSerializer
    finished = 'sold'
    filters = {'category': 'category__name'}
    search_fields = [
        'title', 'description', 'category__name', 'condition__condition', 'location__location',
    ]


class ListingDetail(PostDetail):
    queryset = LISTINGS
    serializer_class = ListingSerializer


class TradeThrottle(ContributionThrottle):
    scope = 'trade'
    rate = '200/hour'


class TradeView(PostView):
    """
    Something to do with a listing. Changes happen one at a time, because
    get_object() waits for any other change to the listing to finish. So call
    it first, in a transaction.
    """
    queryset = LISTINGS
    throttle_classes = [TradeThrottle]

    def get_queryset(self):
        listings = super().get_queryset()
        if self.request.method in SAFE_METHODS:
            return listings
        return listings.select_for_update(of=('self',))

    def is_seller(self, listing):
        return listing.op.user_id == self.request.user.pk

    def check_can_buy(self, listing):
        if self.is_seller(listing):
            raise ValidationError({'detail': "That's your own listing."})
        if listing.sold:
            raise ValidationError({'detail': 'That has been sold.'})


class MyOffer(TradeView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def put(self, request, pk):
        listing = self.get_object()
        self.check_can_buy(listing)
        serializer = OfferSerializer(data=request.data, context=self.get_serializer_context())
        serializer.is_valid(raise_exception=True)
        Offer.objects.update_or_create(
            listing=listing, by=request.user.profile,
            defaults={'amount': serializer.validated_data['amount'], 'created': timezone.now()},
        )
        return Response(status=204)

    @transaction.atomic
    def delete(self, request, pk):
        listing = self.get_object()
        self.check_can_buy(listing)
        listing.offers.filter(by=request.user.profile).delete()
        return Response(status=204)


class OfferList(TradeView):
    """All of them for the seller, and for anyone else, their own."""
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get(self, request, pk):
        listing = self.get_object()
        is_seller = self.is_seller(listing)
        offers = listing.offers.select_related('by__user')
        if not is_seller:
            offers = offers.filter(by__user=request.user) if request.user.is_authenticated else offers.none()
        context = {**self.get_serializer_context(), 'is_seller': is_seller}
        return Response(OfferSerializer(offers, many=True, context=context).data)


class AcceptOffer(TradeView):
    @transaction.atomic
    def post(self, request, pk, offer):
        listing = self.get_object()
        offer = get_object_or_404(listing.offers, pk=offer)
        if listing.sold:
            raise ValidationError({'detail': 'That has been sold.'})
        # The amount the seller saw, in case the buyer has just changed it.
        if request.data.get('amount') != offer.amount:
            raise ValidationError({'detail': 'That offer has just changed. Have another look.'})
        listing.sold, listing.buyer, listing.sold_price = True, offer.by, offer.amount
        listing.save(update_fields=['sold', 'buyer', 'sold_price'])
        return Response(status=204)


class Choices(APIView):
    """What to offer people listing something. Admins can edit these."""

    def get(self, request):
        return Response({
            'categories': ListingType.objects.values_list('name', flat=True),
            'conditions': Condition.objects.values_list('condition', flat=True),
            'locations': Location.objects.values_list('location', flat=True),
        })
