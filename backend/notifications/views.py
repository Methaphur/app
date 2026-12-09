from datetime import timedelta

from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, serializers
from rest_framework.authentication import BaseAuthentication, get_authorization_header
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from app.throttling import ContributionThrottle
from careers import reminders
from clubs import reminders as club_reminders
from listings import auctions
from listings.models import Listing

from .events import bidders
from .models import CHANNELS, Device, Follow, Notification, Preferences
from .serializers import NotificationSerializer, PreferencesSerializer

# The most to show on a phone at once.
MAX_ALERTS = 20

# Notifications being saved at the same moment can appear in a different order
# from their numbers. Phones only ask for higher numbers than they've seen, so
# leave them until that's settled.
SETTLE_TIME = timedelta(seconds=5)


def catch_up():
    """Does what's due, as nothing runs in the background. Call it before looking for notifications."""
    auctions.settle()
    reminders.send_due()
    club_reminders.send_due()


class NotificationThrottle(ContributionThrottle):
    scope = 'notifications'
    rate = '1000/hour'


class Yours(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [NotificationThrottle]

    def get_queryset(self):
        return Notification.objects.visible().filter(user=self.request.user)


class NotificationList(Yours, generics.ListAPIView):
    serializer_class = NotificationSerializer

    def get(self, request):
        catch_up()
        return super().get(request)


class Unread(Yours):
    def get(self, request):
        catch_up()
        return Response({'count': self.get_queryset().filter(read=False).count()})


class ReadSerializer(serializers.Serializer):
    """Says which ones. All of them, if it doesn't."""
    ids = serializers.ListField(child=serializers.IntegerField(), max_length=100, required=False)


class Read(Yours):
    def post(self, request):
        serializer = ReadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        notifications = Notification.objects.filter(user=request.user, read=False)
        if 'ids' in serializer.validated_data:
            notifications = notifications.filter(pk__in=serializer.validated_data['ids'])
        notifications.update(read=True)
        return Response(status=204)


class PreferencesView(Yours, generics.RetrieveUpdateAPIView):
    http_method_names = ['get', 'patch', 'options']
    serializer_class = PreferencesSerializer

    def get_object(self):
        preferences, _ = Preferences.objects.get_or_create(user=self.request.user)
        if self.request.method == 'PATCH':
            # Someone flicking switches quickly sends several changes at once.
            preferences = Preferences.objects.select_for_update().get(pk=preferences.pk)
        return preferences

    @transaction.atomic
    def patch(self, request, *args, **kwargs):
        return super().patch(request, *args, **kwargs)


class FollowSerializer(serializers.Serializer):
    on = serializers.BooleanField()


class FollowListing(Yours):
    """Whether you're told what happens to a listing."""

    def get_listing(self, pk):
        listing = get_object_or_404(Listing.objects.select_related('op', 'auction'), pk=pk)
        if listing.hidden and listing.op.user_id != self.request.user.pk:
            listing = get_object_or_404(Listing.objects.none())
        return listing

    def get(self, request, pk):
        listing, user = self.get_listing(pk), request.user
        follow = Follow.objects.filter(listing=listing, user=user).first()
        return Response({'on': follow.on if follow else (
            listing.op.user_id == user.pk or user.pk in bidders(listing) or listing.offers.filter(by__user=user).exists()
        )})

    def put(self, request, pk):
        listing = self.get_listing(pk)
        serializer = FollowSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        Follow.objects.update_or_create(listing=listing, user=request.user, defaults=serializer.validated_data)
        return Response(status=204)


# --- Phones ---

class RegisterDevice(Yours):
    def post(self, request):
        return Response({'token': Device.register(request.auth)})


class DeviceAuthentication(BaseAuthentication):
    keyword = 'Device'

    def authenticate_header(self, request):
        return self.keyword

    def authenticate(self, request):
        words = get_authorization_header(request).decode('latin-1').split()
        if len(words) != 2 or words[0] != self.keyword:
            return None
        device = Device.objects.filter(digest=Device.make_digest(words[1])).select_related('login__user').first()
        if device is None or not device.login.user.is_active or (device.login.expiry and device.login.expiry < timezone.now()):
            raise AuthenticationFailed()
        return device.login.user, device


class Alerts(APIView):
    """What a phone should show, after the last one it knows of."""
    authentication_classes = [DeviceAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        catch_up()
        preferences = Preferences.objects.filter(user=request.user).first()
        if preferences and preferences.is_quiet():
            return Response([])
        try:
            after = int(request.query_params.get('after', 0))
        except ValueError:
            after = 0
        # Negative or enormous numbers are no use to the database.
        after = min(max(after, request.auth.start), 2 ** 63 - 1)
        alerts = Notification.objects.visible().filter(
            user=request.user, alert=True, read=False, pk__gt=after, created__lt=timezone.now() - SETTLE_TIME,
        )[:MAX_ALERTS]
        return Response([
            {
                'id': each.pk,
                'channel': CHANNELS[each.kind],
                'title': each.title,
                'body': each.body,
                'path': each.path,
            }
            # Oldest first.
            for each in reversed(alerts)
        ])
