from datetime import timedelta

from django.db.models import Exists, F, OuterRef, Q
from django.utils import timezone
from rest_framework import serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from app.posts import PostDetail, PostList, PostView
from app.throttling import ContributionThrottle

from .models import Opportunity, Saved
from .serializers import OpportunitySerializer

# How long those without a deadline stay in the list.
LISTED_FOR = timedelta(days=90)


class OpportunityView(PostView):
    queryset = Opportunity.objects.all()
    serializer_class = OpportunitySerializer

    def get_queryset(self):
        # Nobody's, if they're logged out.
        saved = Saved.objects.filter(opportunity=OuterRef('pk'), user=self.request.user.pk)
        return super().get_queryset().annotate(saved=Exists(saved))


class OpportunityList(OpportunityView, PostList):
    finished = 'closed'
    filters = {'category': 'category'}
    search_fields = ['category', 'title', 'organisation', 'description']

    def still_listed(self, posts):
        # People can always find what they saved.
        if 'saved' in self.request.query_params:
            return posts
        now = timezone.now()
        return super().still_listed(posts).filter(
            Q(deadline__gte=timezone.localdate(now)) | Q(deadline=None, created__gt=now - LISTED_FOR),
        )

    def filter_queryset(self, posts):
        posts = super().filter_queryset(posts)
        if 'saved' in self.request.query_params:
            posts = posts.filter(saved=True)
        if 'mine' in self.request.query_params:
            return posts
        return posts.order_by(F('deadline').asc(nulls_last=True), '-created')


class OpportunityDetail(OpportunityView, PostDetail):
    pass


class SaveThrottle(ContributionThrottle):
    scope = 'save'
    rate = '200/hour'


class SaveSerializer(serializers.Serializer):
    on = serializers.BooleanField()


class Save(OpportunityView):
    """Whether you're reminded of an opportunity."""
    permission_classes = [IsAuthenticated]
    throttle_classes = [SaveThrottle]

    def put(self, request, pk):
        opportunity = self.get_object()
        serializer = SaveSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        if serializer.validated_data['on']:
            Saved.objects.get_or_create(user=request.user, opportunity=opportunity)
        else:
            Saved.objects.filter(user=request.user, opportunity=opportunity).delete()
        return Response(status=204)
