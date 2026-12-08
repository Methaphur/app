from rest_framework.response import Response
from rest_framework.views import APIView

from app.posts import PostDetail, PostList

from .models import Condition, Listing, ListingType, Location
from .serializers import ListingSerializer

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


class Choices(APIView):
    """What to offer people listing something. Admins can edit these."""

    def get(self, request):
        return Response({
            'categories': ListingType.objects.values_list('name', flat=True),
            'conditions': Condition.objects.values_list('condition', flat=True),
            'locations': Location.objects.values_list('location', flat=True),
        })
