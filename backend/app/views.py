from django.conf import settings
from django.db import connection
from rest_framework import serializers
from rest_framework.decorators import (
    api_view, authentication_classes, permission_classes, throttle_classes,
)
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle

from .models import Usage
from .usage import count_use


@api_view(['GET'])
@authentication_classes([])  # An expired token mustn't stop the check.
@permission_classes([AllowAny])
def app_info(request):
    """What the Android app asks when it opens: where the server is, and whether it's out of date."""
    server = settings.APP_URL or request.build_absolute_uri('/').rstrip('/')
    apk = settings.APK_URL if settings.APK_VERSION else ''
    if apk.startswith('/'):
        apk = server + apk
    return Response({'server': server, 'latest_apk': settings.APK_VERSION, 'apk_url': apk})


@api_view(['GET'])
@permission_classes([AllowAny])
def health(request):
    """For Docker and monitoring: fails if the database is unreachable."""
    with connection.cursor() as cursor:
        cursor.execute('SELECT 1')
    return Response({'status': 'ok'})


class UsageThrottle(AnonRateThrottle):
    """By address. High, because many people may share one."""

    scope = 'usage'
    rate = '600/hour'


class UsageSerializer(serializers.Serializer):
    platform = serializers.ChoiceField(Usage.PLATFORMS)
    version = serializers.RegexField(r'^[0-9]{0,16}$', allow_blank=True, default='')
    sections = serializers.DictField(
        child=serializers.ListField(child=serializers.ChoiceField(Usage.PERIODS), max_length=3),
        allow_empty=False,
    )

    def validate_sections(self, sections):
        known = dict(Usage.SECTIONS)
        if len(sections) > 2 or any(name not in known for name in sections):
            raise serializers.ValidationError('Unknown section.')
        return {name: set(periods) for name, periods in sections.items()}


@api_view(['POST'])
@authentication_classes([])  # Who is using the app is never read.
@permission_classes([AllowAny])
@throttle_classes([UsageThrottle])
def seen(request):
    """Counts a use of the app and a section, in the periods it's new in: see usage.py."""
    data = UsageSerializer(data=request.data)
    data.is_valid(raise_exception=True)
    count_use(data.validated_data['sections'], data.validated_data['platform'], data.validated_data['version'])
    return Response(status=204)
