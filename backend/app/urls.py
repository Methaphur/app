from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path

from . import views

# Everything else is the React app, served by nginx (or Vite in development).
urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/health/', views.health),
]

# Only does anything when DEBUG is on. nginx serves uploads in production.
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
