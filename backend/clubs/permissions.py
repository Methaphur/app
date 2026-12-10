from rest_framework.permissions import SAFE_METHODS, BasePermission

from app.throttling import ContributionThrottle


class ManagesOrReadOnly(BasePermission):
    """For a club, or one of its events. The views work out whether you manage it."""

    message = "You don't manage that club."

    def has_object_permission(self, request, view, thing):
        return request.method in SAFE_METHODS or getattr(thing, 'manages', False)


class EventThrottle(ContributionThrottle):
    scope = 'event'
    rate = '60/hour'


class FollowThrottle(ContributionThrottle):
    """For subscribing, and saying you're interested."""
    scope = 'follow'
    rate = '200/hour'
