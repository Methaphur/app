from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from knox.views import LogoutView

from . import auth, views

# Everything else is the React app, served by nginx (or Vite in development).
urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/health/', views.health),
    path('api/app/', views.app_info),
    path('api/app/seen/', views.seen),
    path('api/auth/signup/', auth.Signup.as_view()),
    path('api/auth/signup/confirm/', auth.SignupConfirm.as_view()),
    path('api/auth/reset/', auth.Reset.as_view()),
    path('api/auth/reset/confirm/', auth.ResetConfirm.as_view()),
    path('api/auth/login/', auth.Login.as_view()),
    path('api/auth/logout/', LogoutView.as_view()),
    path('api/auth/me/', auth.Me.as_view()),
    path('api/archive/', include('archive.urls')),
    path('api/careers/', include('careers.urls')),
    path('api/events/', include('clubs.urls')),
    path('api/lnf/', include('lnf.urls')),
    path('api/listings/', include('listings.urls')),
    path('api/notifications/', include('notifications.urls')),
]

# Only does anything when DEBUG is on. nginx serves uploads in production.
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
