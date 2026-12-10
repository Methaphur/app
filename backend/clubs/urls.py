from django.urls import path

from . import views

urlpatterns = [
    path('', views.EventList.as_view()),
    path('<int:pk>/', views.EventDetail.as_view()),
    path('<int:pk>/interested/', views.Interested.as_view()),
    path('<int:pk>/calendar.ics', views.event_calendar),
    path('clashes/', views.Clashes.as_view()),
    path('clubs/', views.ClubList.as_view()),
    path('clubs/<int:pk>/', views.ClubDetail.as_view()),
    path('clubs/<int:pk>/subscribed/', views.Subscribe.as_view()),
    path('clubs/<int:pk>/calendar.ics', views.club_calendar),
    path('venues/', views.VenueList.as_view()),
    path('periods/', views.PeriodList.as_view()),
]
