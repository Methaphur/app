from datetime import date

from django.db.models import Count, Exists, OuterRef, Q, Subquery
from django.db.models.functions import Coalesce
from django.utils import timezone
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated, IsAuthenticatedOrReadOnly
from rest_framework.response import Response

from .models import Club, Period, Subscription, Venue
from .permissions import EventThrottle, FollowThrottle, ManagesOrReadOnly
from .serializers import ClubSerializer, OnSerializer, PeriodSerializer, VenueSerializer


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

