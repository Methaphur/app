from django.urls import path

from . import views

urlpatterns = [
    path('', views.NotificationList.as_view()),
    path('unread/', views.Unread.as_view()),
    path('read/', views.Read.as_view()),
    path('preferences/', views.PreferencesView.as_view()),
    path('listings/<int:pk>/', views.FollowListing.as_view()),
    path('device/', views.RegisterDevice.as_view()),
    path('alerts/', views.Alerts.as_view()),
]
