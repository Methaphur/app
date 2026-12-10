from django.db import transaction

from app.posts import PostDetail, PostList
from notifications import events

from .models import Item
from .serializers import ItemSerializer


class ItemList(PostList):
    queryset = Item.objects.all()
    serializer_class = ItemSerializer
    finished = 'claimed'
    filters = {'kind': 'kind'}
    search_fields = ['category', 'location', 'desc']

    @transaction.atomic
    def perform_create(self, serializer):
        super().perform_create(serializer)
        events.new_item(serializer.instance)


class ItemDetail(PostDetail):
    queryset = Item.objects.all()
    serializer_class = ItemSerializer
