from rest_framework.throttling import UserRateThrottle


class ContributionThrottle(UserRateThrottle):
    """Limits how much one person can add or change. Reading isn't limited."""

    def allow_request(self, request, view):
        return request.method in ('GET', 'HEAD', 'OPTIONS') or super().allow_request(request, view)
