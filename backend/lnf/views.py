from app.posts import PostDetail, PostList

from .models import Item
from .serializers import ItemSerializer


class ItemList(PostList):
    queryset = Item.objects.all()
    serializer_class = ItemSerializer
    finished = 'claimed'
    filters = {'kind': 'kind', 'category': 'category'}
    search_fields = ['category', 'location', 'desc']


class ItemDetail(PostDetail):
    queryset = Item.objects.all()
    serializer_class = ItemSerializer
