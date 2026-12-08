from django.db import transaction
from django.db.models import Count, OuterRef, Q, Subquery
from django.db.models.functions import Coalesce
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.permissions import SAFE_METHODS, IsAuthenticated, IsAuthenticatedOrReadOnly
from rest_framework.response import Response
from rest_framework.views import APIView

from app.posts import PostDetail, PostList, PostView
from app.throttling import ContributionThrottle
from notifications import events

from . import auctions
from .models import Bid, Condition, Listing, ListingType, Location, Offer
from .serializers import BidSerializer, ListingSerializer, OfferSerializer, ReopenSerializer

BIDS = Bid.objects.filter(auction__listing=OuterRef('pk'))
LISTINGS = Listing.objects.select_related('category', 'condition', 'location', 'auction').annotate(
    highest=Subquery(BIDS.values('amount')[:1]),
    highest_user=Subquery(BIDS.values('by__user')[:1]),
    bid_count=Coalesce(Subquery(BIDS.order_by().values('auction').annotate(n=Count('pk')).values('n')), 0),
)


class UpToDate(PostView):
    """Closes any auctions that have ended, before doing anything else."""

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        auctions.settle()


class Locked(UpToDate):
    """
    Changes to a listing happen one at a time: get_object() waits for any other
    to finish. So call it in a transaction, before looking at anything.
    """

    def get_object(self):
        if self.request.method not in SAFE_METHODS:
            # A query of its own, so that the next one sees what we waited for.
            Listing.objects.select_for_update().order_by('pk').filter(pk=self.kwargs['pk']).first()
        return super().get_object()


class ListingList(UpToDate, PostList):
    queryset = LISTINGS
    serializer_class = ListingSerializer
    finished = 'sold'
    filters = {'category': 'category__name'}
    search_fields = [
        'title', 'description', 'category__name', 'condition__condition', 'location__location',
    ]

    @transaction.atomic
    def perform_create(self, serializer):
        super().perform_create(serializer)
        events.new_listing(serializer.instance)

    def still_listed(self, posts):
        recently = timezone.now() - auctions.LISTED_FOR
        return posts.filter(
            Q(auction=None, sold=False) | (Q(auction__isnull=False) & (Q(auction__closed=None) | Q(auction__closed__gt=recently))),
        )

    def filter_queryset(self, posts):
        posts = super().filter_queryset(posts)
        return posts.filter(auction__isnull=False) if 'auction' in self.request.query_params else posts


class ListingDetail(Locked, PostDetail):
    queryset = LISTINGS
    serializer_class = ListingSerializer

    @transaction.atomic
    def patch(self, request, *args, **kwargs):
        return super().patch(request, *args, **kwargs)

    def perform_update(self, serializer):
        was_sold = serializer.instance.sold
        super().perform_update(serializer)
        if serializer.instance.sold and not was_sold:
            events.listing_sold(serializer.instance)

    @transaction.atomic
    def delete(self, request, *args, **kwargs):
        return super().delete(request, *args, **kwargs)


class TradeThrottle(ContributionThrottle):
    scope = 'trade'
    rate = '200/hour'


class TradeView(Locked):
    """Something to do with a listing."""
    queryset = LISTINGS
    throttle_classes = [TradeThrottle]
    for_auctions = False

    def is_seller(self, listing):
        return listing.op.user_id == self.request.user.pk

    def check_can_buy(self, listing):
        if self.is_seller(listing):
            raise ValidationError({'detail': "That's your own listing."})
        if hasattr(listing, 'auction') != self.for_auctions:
            raise NotFound()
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
        amount = serializer.validated_data['amount']
        previous = listing.offers.filter(by=request.user.profile).first()
        if previous and previous.amount == amount:
            return Response(status=204)
        offer, _ = Offer.objects.update_or_create(
            listing=listing, by=request.user.profile, defaults={'amount': amount, 'created': timezone.now()},
        )
        events.offer_made(listing, offer)
        return Response(status=204)

    @transaction.atomic
    def delete(self, request, pk):
        listing = self.get_object()
        self.check_can_buy(listing)
        listing.offers.filter(by=request.user.profile).delete()
        return Response(status=204)


class OfferList(TradeView):
    """All of them for the seller, and for anyone else, their own."""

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
        events.listing_sold(listing)
        return Response(status=204)


class AuctionView(TradeView):
    for_auctions = True

    def get_auction(self):
        listing = self.get_object()
        if not hasattr(listing, 'auction'):
            raise NotFound()
        return listing.auction


class BidList(AuctionView):
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get(self, request, pk):
        auction = self.get_auction()
        context = {**self.get_serializer_context(), 'is_seller': self.is_seller(auction.listing)}
        bids = auction.bids.select_related('by__user')
        return Response(BidSerializer(bids, many=True, context=context).data)

    @transaction.atomic
    def post(self, request, pk):
        auction = self.get_auction()
        self.check_can_buy(auction.listing)
        serializer = BidSerializer(data=request.data, context=self.get_serializer_context())
        serializer.is_valid(raise_exception=True)
        auctions.bid(auction, request.user.profile, serializer.validated_data['amount'])
        return Response(status=204)


class CloseAuction(AuctionView):
    @transaction.atomic
    def post(self, request, pk):
        auction = self.get_auction()
        if auction.closed:
            raise ValidationError({'detail': 'This auction is already over.'})
        sell = request.data.get('sell')
        if not isinstance(sell, bool):
            raise ValidationError({'sell': 'Say whether to sell it.'})
        auctions.close(auction, timezone.now(), sell, by_seller=True)
        return Response(status=204)


class ReopenAuction(AuctionView):
    @transaction.atomic
    def post(self, request, pk):
        auction = self.get_auction()
        if not auction.closed:
            raise ValidationError({'detail': 'This auction is already open.'})
        serializer = ReopenSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        auctions.reopen(auction, **serializer.validated_data)
        return Response(status=204)


class Choices(APIView):
    """What to offer people listing something. Admins can edit these."""

    def get(self, request):
        return Response({
            'categories': ListingType.objects.values_list('name', flat=True),
            'conditions': Condition.objects.values_list('condition', flat=True),
            'locations': Location.objects.values_list('location', flat=True),
        })
