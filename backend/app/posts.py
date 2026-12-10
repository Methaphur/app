"""
What Lost & Found, Listings and Careers share. Anyone can look at posts and see how to
reach whoever made them, without logging in. Only the owner can change or delete one.
"""

from django.db import transaction
from django.db.models import Q
from rest_framework import generics, serializers
from rest_framework.permissions import SAFE_METHODS, BasePermission, IsAuthenticatedOrReadOnly

from .photos import PhotoField
from .throttling import ContributionThrottle


class IsOwnerOrReadOnly(BasePermission):
    message = "That isn't your post."

    def has_object_permission(self, request, view, post):
        return request.method in SAFE_METHODS or post.op.user_id == request.user.pk


class PostThrottle(ContributionThrottle):
    scope = 'post'
    rate = '60/hour'


class PostSerializer(serializers.ModelSerializer):
    photo = PhotoField()
    mine = serializers.SerializerMethodField()
    contact = serializers.SerializerMethodField()
    # Only read as part of `contact`, which keeps them out of lists.
    phone = serializers.RegexField(
        r'^\+?[0-9][0-9 ()-]{5,18}$', required=False, allow_blank=True, write_only=True,
        error_messages={'invalid': "That doesn't look like a phone number."},
    )
    other_contact = serializers.CharField(max_length=200, required=False, allow_blank=True, write_only=True)

    class Meta:
        fields = ['id', 'photo', 'created', 'hidden', 'mine', 'contact', 'phone', 'other_contact']
        read_only_fields = ['created', 'hidden']

    def get_mine(self, post):
        return post.op.user_id == self.context['request'].user.pk

    def get_contact(self, post):
        """Left out of lists, so that nobody can collect everyone's addresses at once."""
        if isinstance(self.parent, serializers.ListSerializer):
            return None
        return {
            'name': post.op.user.name,
            'email': post.op.user.email,
            'phone': post.phone,
            'other': post.other_contact,
        }

    def update(self, post, data):
        # The storage, not the field's file, which is about to change.
        storage, old = post.photo.storage, post.photo.name
        post = super().update(post, data)
        if old and old != post.photo.name:
            transaction.on_commit(lambda: storage.delete(old))
        return post


class PostView(generics.GenericAPIView):
    permission_classes = [IsAuthenticatedOrReadOnly, IsOwnerOrReadOnly]
    throttle_classes = [PostThrottle]

    def get_queryset(self):
        visible = Q(hidden=False)
        if self.request.user.is_authenticated:
            visible |= Q(op__user=self.request.user)
        return super().get_queryset().filter(visible).select_related('op__user')


class PostList(PostView, generics.ListCreateAPIView):
    # The field that says a post is finished with.
    finished = None
    # Query parameters, and what they match.
    filters = {}
    search_fields = []

    def filter_queryset(self, posts):
        params = self.request.query_params
        if 'mine' in params:
            user = self.request.user
            posts = posts.filter(op__user=user) if user.is_authenticated else posts.none()
        else:
            posts = self.still_listed(posts.filter(hidden=False))
        for name, lookup in self.filters.items():
            if params.get(name):
                posts = posts.filter(**{lookup: params[name]})
        for word in params.get('q', '').split():
            posts = posts.filter(Q(
                *((f'{field}__icontains', word) for field in self.search_fields),
                _connector=Q.OR,
            ))
        return posts

    def still_listed(self, posts):
        return posts.filter(**{self.finished: False})

    def perform_create(self, serializer):
        serializer.save(op=self.request.user.profile)


class PostDetail(PostView, generics.RetrieveUpdateDestroyAPIView):
    http_method_names = ['get', 'head', 'options', 'patch', 'delete']
