from django.urls import path

from . import views

urlpatterns = [
    path('clubs/', views.ClubList.as_view()),
    path('clubs/<int:pk>/', views.ClubDetail.as_view()),
    path('clubs/<int:pk>/subscribed/', views.Subscribe.as_view()),
    path('venues/', views.VenueList.as_view()),
    path('periods/', views.PeriodList.as_view()),
]
