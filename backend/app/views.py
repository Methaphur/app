from django.conf import settings
from django.db import connection
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response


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
